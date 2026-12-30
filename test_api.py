"""Fast tests for the HTTP contract. Uses an injected fixture, never the model service."""
import copy,hashlib,threading,unittest
from fastapi.testclient import TestClient
from service import create_app,Settings
from pathlib import Path

CORPUS={i:{"doc_id":i,"title":f"Synthetic study {i}","abstract":[f"Synthetic rationale sentence {i}."]} for i in (1,2,3)}
def fixture(claim,method,conflict=False):
    docs=[]
    for i in (1,2,3):
        d=CORPUS[i];s=d["abstract"][0]
        accepted=i==1 or (i==2 and conflict)
        label="SUPPORT" if i==1 else "CONTRADICT" if i==2 and conflict else "NOINFO"
        cites=[dict(doc_id=i,title=d["title"],sentence_index=0,sentence_text=s,
              sentence_sha256=hashlib.sha256(s.encode()).hexdigest(),rationale_probability=.90,corpus_sentence_verified=True)]
        docs.append(dict(doc_id=i,rank=i,title=d["title"],label=label,model_confidence=.99,
            accepted_for_verdict=accepted,rejection_reasons=[] if accepted else ["MODEL_NOINFO"],
            citations=cites,ce_logit=5.-i,ce_rank=i,rrf_score=.03,authority_score=.5,temporal_score=.5,
            study_design="unknown",metadata_available=False,metadata_source="neutral_unknown",
            retraction_metadata_flag=False,lexical_coverage=.1,shared_claim_terms=[],missing_marker_tokens=[]))
    pairs=[dict(support_doc_id=1,contradict_doc_id=2,shared_claim_terms=[],both_marker_matches=True,
        context_signal="CONTEXT_ALIGNMENT_UNCERTAIN",status="POTENTIAL_CONFLICT_REQUIRES_HUMAN_REVIEW")] if conflict else []
    return dict(claim=claim,method=method,metadata_mode="original_observed",
        verdict="NOINFO" if conflict else "SUPPORT",
        decision_status="CONFLICT_ABSTAIN" if conflict else "SUPPORTING_EVIDENCE_FOUND",
        documents=docs,conflict_detected=conflict,conflict_pairs=pairs,supporting_document_ids=[1],
        contradicting_document_ids=[2] if conflict else [],latency_ms={"end_to_end":1.},
        retrieval=dict(bm25_ids=list(range(1,51)),dense_ids=list(range(1,51)),rrf_ids=list(range(1,51)),
        cross_encoder=[dict(doc_id=i,ce_logit=5.-i,ce_rank=i,rrf_score=.02) for i in range(1,21)],
        latency_ms={"bm25":.01}),limitations=["Synthetic test fixture only."])
class DummyEngine:
    corpus=CORPUS
    def __init__(self):self.calls=0;self.behavior="normal"
    def verify(self,claim,method):
        self.calls+=1
        if self.behavior=="error":raise RuntimeError("sensitive internal test detail")
        r=fixture(claim,method,self.behavior=="conflict")
        if self.behavior=="invalid_citation":r["documents"][0]["citations"][0]["sentence_text"]="tampered"
        return r

class APITests(unittest.TestCase):
    def setUp(self):
        self.engine=DummyEngine()
        self.app=create_app(Settings(Path(".")),lambda _: (self.engine,{"device":"cpu","corpus_documents":3}))
        self.ctx=TestClient(self.app);self.client=self.ctx.__enter__()
    def tearDown(self):self.ctx.__exit__(None,None,None)
    def test_health_ready(self):
        self.assertEqual(self.client.get("/health").json()["status"],"ok")
        self.assertEqual(self.client.get("/ready").json()["status"],"ready")
    def test_capabilities(self):
        r=self.client.get("/api/v1/capabilities").json();self.assertEqual(r["device"],"cpu");self.assertEqual(r["max_concurrent_inferences"],1)
    def test_openapi(self):
        r=self.client.get("/openapi.json");self.assertEqual(r.status_code,200);self.assertIn("/api/v1/verify",r.json()["paths"])
    def test_valid_claim(self):
        r=self.client.post("/api/v1/verify",json={"claim":"  New claim  "})
        self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()["claim"],"New claim");self.assertEqual(self.engine.calls,1);self.assertIsNone(r.json()["retrieval"])
    def test_cross_encoder_trace(self):
        r=self.client.post("/api/v1/verify",json={"claim":"Another claim","method":"cross_encoder","include_retrieval_trace":True})
        self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()["method"],"cross_encoder");self.assertEqual(len(r.json()["retrieval"]["cross_encoder"]),20)
    def test_conflict_abstention(self):
        self.engine.behavior="conflict";r=self.client.post("/api/v1/verify",json={"claim":"Conflict fixture"})
        self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()["verdict"],"NOINFO");self.assertTrue(r.json()["conflict_detected"])
    def test_invalid_requests_do_not_call_engine(self):
        for payload in ({},{"claim":""},{"claim":"   "},{"claim":23},{"claim":"x"*2001},{"claim":"x","method":"tfidf"},{"claim":"x","extra":1},{"claim":"x","include_retrieval_trace":"true"}):
            r=self.client.post("/api/v1/verify",json=payload)
            self.assertEqual(r.status_code,422,r.text)
        self.assertEqual(self.engine.calls,0)
    def test_bad_citation_fails_closed(self):
        self.engine.behavior="invalid_citation";r=self.client.post("/api/v1/verify",json={"claim":"Claim"})
        self.assertEqual(r.status_code,500);self.assertNotIn("tampered",r.text)
    def test_internal_error_sanitized_and_gate_released(self):
        self.engine.behavior="error";r=self.client.post("/api/v1/verify",json={"claim":"Claim"})
        self.assertEqual(r.status_code,500);self.assertNotIn("sensitive internal",r.text)
        self.engine.behavior="normal";self.assertEqual(self.client.post("/api/v1/verify",json={"claim":"Claim"}).status_code,200)
    def test_busy(self):
        self.app.state.inference_gate.acquire()
        try:
            r=self.client.post("/api/v1/verify",json={"claim":"Claim"});self.assertEqual(r.status_code,429);self.assertEqual(r.headers["retry-after"],"5")
        finally:self.app.state.inference_gate.release()
        self.assertEqual(self.engine.calls,0)
    def test_readiness_unavailable(self):
        self.app.state.ready=False
        self.assertEqual(self.client.get("/ready").status_code,503)
        self.assertEqual(self.client.post("/api/v1/verify",json={"claim":"Claim"}).status_code,503)
        self.assertEqual(self.engine.calls,0)
    def test_unknown_endpoint(self):
        self.assertEqual(self.client.get("/unknown").status_code,404)
    def test_malformed_json(self):
        r=self.client.post("/api/v1/verify",content="{",headers={"content-type":"application/json"})
        self.assertEqual(r.status_code,422);self.assertEqual(self.engine.calls,0)

if __name__=="__main__":unittest.main()
