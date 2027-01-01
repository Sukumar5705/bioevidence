import unittest, tempfile
from pathlib import Path
from engine import aggregate,authority_rank,rrf,official_prediction,check_citation,citation,load_metadata
from test_core import apply,doc,CORPUS
from artifacts import safe,sha
from service import create_app,Settings
from test_api import DummyEngine
from fastapi.testclient import TestClient
import json,hashlib

class Regression(unittest.TestCase):
    def test_support_boundary(self):
        for score,expected in [(.989,False),(.99,True),(1.,True)]:
            self.assertEqual(apply([doc(2,"SUPPORT",score,2)])[0]["accepted_for_verdict"],expected)
    def test_contradict_boundary(self):
        for score,expected in [(.599,False),(.60,True),(.61,True)]:
            self.assertEqual(apply([doc(2,"CONTRADICT",score,2)])[0]["accepted_for_verdict"],expected)
    def test_nan_rejected(self):
        self.assertFalse(apply([doc(1,"SUPPORT",float("nan"),1)])[0]["accepted_for_verdict"])
    def test_respect_rejected_opposition(self):
        d=apply([doc(1,"SUPPORT",.8,1),doc(2,"CONTRADICT",.59,2)])
        self.assertEqual(aggregate(d)["verdict"],"SUPPORT")
        self.assertEqual(set(official_prediction(1,{"documents":d})["evidence"]),{"1"})
    def test_noinfo_empty(self):
        self.assertEqual(aggregate([])["verdict"],"NOINFO")
    def test_contradiction_only(self):
        self.assertEqual(aggregate(apply([doc(1,"CONTRADICT",.85,1)]))["verdict"],"CONTRADICT")
    def test_duplicate_pmid(self):
        a,b=doc(1,"SUPPORT",.9,1),doc(2,"CONTRADICT",.9,2)
        a["pmid"]=123
        b["pmid"]="123"
        self.assertEqual(aggregate(apply([a,b]))["decision_status"],"SAME_SOURCE_DISAGREEMENT")
    def test_bad_citation_fields(self):
        c=citation(CORPUS[1],0,.9)
        for k,v in [("sentence_index",-1),("sentence_index",True),("sentence_sha256","0"*64),("doc_id",2)]:
            self.assertFalse(check_citation({**c,k:v},CORPUS))
    def test_wrong_doc_binding(self):
        d=doc(1,"SUPPORT",.9,1)
        d["citations"]=[citation(CORPUS[2],0,.9)]
        self.assertIn("INVALID_CORPUS_CITATION",apply([d])[0]["rejection_reasons"])
    def test_rrf_tie(self):
        order,s=rrf([2,1],[1,2])
        self.assertEqual(order,[1,2])
        self.assertAlmostEqual(s[1],1/61+1/62)
    def test_study_design_tie(self):
        rows=[dict(doc_id=i,ce_logit=1.,ce_rank=i) for i in (1,2)]
        meta={i:dict(authority_score=.2 if i==1 else .95,temporal_score=.5) for i in (1,2)}
        self.assertEqual(authority_rank(rows,meta)[0]["doc_id"],2)
    def test_temporal_tie(self):
        rows=[dict(doc_id=i,ce_logit=-4.,ce_rank=i) for i in (1,2)]
        meta={i:dict(authority_score=.5,temporal_score=i/2) for i in (1,2)}
        best=authority_rank(rows,meta)[0]
        self.assertEqual(best["doc_id"],2)
        self.assertAlmostEqual(best["authority_ranking_score"],.55)
    def test_unknown_neutral(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"metadata"
            p.mkdir()
            (p/"authority_original_observed.json").write_text("{}")
            d=load_metadata(Path(t),CORPUS,"original_observed")[1]
            self.assertEqual((d["authority_score"],d["temporal_score"],d["metadata_available"]),(.5,.5,False))
    def test_invalid_archive_paths(self):
        for s in ("../file","/file","models/../../file"):
            with self.assertRaises(RuntimeError):safe(s)
    def test_http_length_and_privacy(self):
        app=create_app(Settings(Path(".")),lambda _:(DummyEngine(),{}))
        with TestClient(app) as c:
            self.assertEqual(c.post("/api/v1/verify",json={"claim":"a"*2000}).status_code,200)
            r=c.post("/api/v1/verify",json={"claim":"private"*300})
            self.assertEqual(r.status_code,422)
            self.assertNotIn("private",r.text)
    def test_request_isolation(self):
        with TestClient(create_app(Settings(Path(".")),lambda _:(DummyEngine(),{}))) as c:
            a,b=[c.post("/api/v1/verify",json={"claim":s}).json() for s in ("First","Second")]
            self.assertNotEqual(a["request_id"],b["request_id"])
            self.assertEqual([a["claim"],b["claim"]],["First","Second"])


def test_verisci_evidence_first_input_order():
    from engine import TorchBackend

    backend = TorchBackend.__new__(TorchBackend)
    calls = []

    def fake_forward(
        name, first, second=None,
        maxlen=512, dimension=1
    ):
        calls.append(
            (name, first, second, dimension)
        )
        return calls

    backend._forward = fake_forward

    claim = "Example biomedical claim."
    evidence = ["Example evidence sentence."]

    backend._verify_logits(
        "rationale", claim, evidence, 2
    )

    backend._verify_logits(
        "label", claim, evidence, 3
    )

    assert calls == [
        (
            "rationale",
            evidence,
            [claim],
            2
        ),
        (
            "label",
            evidence,
            [claim],
            3
        )
    ]

    assert backend.join_evidence(
        ["First sentence.", "Second sentence."]
    ) == "First sentence. Second sentence."


