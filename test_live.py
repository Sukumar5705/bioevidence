import pytest,os,json,hashlib
from pathlib import Path
from fastapi.testclient import TestClient
from service import create_app,Settings
from artifacts import sha
pytestmark=[pytest.mark.live,pytest.mark.skipif(os.getenv("BIO_RUN_LIVE")!="1",reason="Set BIO_RUN_LIVE=1 for CPU integration")]
ROOT=Path(os.getenv("BIOEVIDENCE_RUNTIME_DIR","runtime"))
@pytest.fixture(scope="module")
def client():
    with TestClient(create_app(Settings(ROOT))) as c:yield c

def test_runtime_integrity(client):
    info=client.get("/api/v1/capabilities").json()
    assert info["device"]=="cpu" and info["corpus_documents"]==5183
    assert set(info["loaded_models"])=={"query_encoder","cross_encoder","rationale","label"}
    assert info["artifact_manifest_sha256"]==sha(ROOT/"artifact_manifest.json")
    assert client.get("/ready").json()["status"]=="ready"

@pytest.fixture(scope="module")
def results(client):
    # A corpus sentence exercises evidence selection without using gold annotations.
    corpus=client.app.state.engine.corpus
    text=next(s for i in sorted(corpus) for s in reversed(corpus[i]["abstract"]) if 70<=len(s)<=220)
    def call(claim,mode):
        r=client.post("/api/v1/verify",json=dict(claim=claim,method=mode,include_retrieval_trace=True))
        assert r.status_code==200,r.text[:300]
        return r.json()
    records=[call(text,"bioevidence"),call(text,"bioevidence"),call("Researchers assessed associations between physical activity and cardiovascular outcomes.","cross_encoder")]
    out=os.getenv("BIO_REPORT_DIR")
    if out: (Path(out)/"live_responses.json").write_text(json.dumps(records,indent=2,allow_nan=False))
    return records

def test_stable_repeat(results):
    a,b,_=results
    assert a["request_id"]!=b["request_id"]
    for key in ("verdict","decision_status","conflict_pairs"):assert a[key]==b[key]
    def signature(r):return [(d["doc_id"],d["label"],d["accepted_for_verdict"],[c["sentence_index"] for c in d["citations"]]) for d in r["documents"]]
    assert signature(a)==signature(b)

def test_retrieval_alignment(results,client):
    for r in results:
        t=r["retrieval"]
        for key in ("bm25_ids","dense_ids","rrf_ids"):
            assert len(t[key])==len(set(t[key]))==50
            assert set(t[key])<=client.app.state.engine.corpus.keys()
        ce=t["cross_encoder"]
        assert len(ce)==20 and {x["doc_id"] for x in ce}==set(t["rrf_ids"][:20])
        assert [x["ce_logit"] for x in ce]==sorted([x["ce_logit"] for x in ce],reverse=True)
        assert r["latency_ms"]["end_to_end"]>0

def test_ranking_modes(results):
    full,_,hybrid=results
    assert hybrid["method"]=="cross_encoder" and full["method"]=="bioevidence"
    assert [d["ce_rank"] for d in hybrid["documents"]]==[1,2,3]
    for d in full["documents"]:
        expected=.7*d["normalized_relevance"]+.2*d["authority_score"]+.1*d["temporal_score"]
        assert d["authority_ranking_score"]==pytest.approx(expected)

def test_corpus_citations(results,client):
    for r in results:
        for d in r["documents"]:
            src=client.app.state.engine.corpus[d["doc_id"]]
            assert d["title"]==src["title"]
            if d["accepted_for_verdict"]:
                assert d["citations"] and not d["retraction_metadata_flag"]
                assert d["label"] in ("SUPPORT","CONTRADICT")
            for c in d["citations"]:
                assert c["doc_id"]==d["doc_id"] and 0<=c["sentence_index"]<len(src["abstract"])
                s=src["abstract"][c["sentence_index"]]
                assert c["sentence_text"]==s and c["sentence_sha256"]==hashlib.sha256(s.encode()).hexdigest()
    # Independent real-corpus round trip even when all live verdicts abstain.
    from engine import citation,check_citation
    corpus=client.app.state.engine.corpus
    doc=next(d for d in corpus.values() if d["abstract"])
    c=citation(doc,0,.9)
    assert check_citation(c,corpus)
    c["sentence_text"]+=" changed"
    assert not check_citation(c,corpus)
