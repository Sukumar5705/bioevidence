"""Small deterministic unit checks; no weights needed. Real smoke tests run in the notebook."""
from engine import rrf,authority_rank,citation,check_citation,accept_documents,aggregate,official_prediction,EvidenceEngine
import numpy as np
POLICY=dict(preserve_first=True,support_threshold=.99,contradict_threshold=.60,rank_penalty=0.,
            minimum_overlap=0.,require_marker_match=False)
CORPUS={1:dict(doc_id=1,title="Trial A",abstract=["A treatment reduced symptoms."]),
        2:dict(doc_id=2,title="Trial B",abstract=["The treatment did not reduce symptoms."])}
def doc(i,label,conf,rank):
    return dict(doc_id=i,title=CORPUS[i]["title"],rank=rank,label=label,model_confidence=conf,
                citations=[citation(CORPUS[i],0,.9)],retraction_metadata_flag=False)
def apply(docs):
    return accept_documents("The treatment reduced symptoms.",docs,POLICY,{},1.,CORPUS)
def test_rrf():
    ranks,s=rrf([1,2],[2,3]);assert ranks[0]==2 and len(ranks)==3
def test_authority_rank():
    rows=[dict(doc_id=1,ce_logit=10.,ce_rank=1),dict(doc_id=2,ce_logit=5.,ce_rank=2)]
    meta={i:dict(authority_score=.5,temporal_score=.5) for i in (1,2)}
    out=authority_rank(rows,meta);assert out[0]["doc_id"]==1 and abs(out[0]["authority_ranking_score"]-.85)<1e-12
def test_citation():
    c=citation(CORPUS[1],0,.9);assert check_citation(c,CORPUS)
    c["sentence_text"]="Altered";assert not check_citation(c,CORPUS)
def test_policy():
    d=apply([doc(1,"SUPPORT",.7,1),doc(2,"SUPPORT",.98,2)])
    assert d[0]["accepted_for_verdict"] and not d[1]["accepted_for_verdict"]
    d=apply([doc(1,"NOINFO",.99,1),doc(2,"CONTRADICT",.59,2)])
    assert aggregate(d)["verdict"]=="NOINFO"
def test_conflict():
    d=apply([doc(1,"SUPPORT",.8,1),doc(2,"CONTRADICT",.8,2)])
    r=aggregate(d);assert r["verdict"]=="NOINFO" and r["conflict_detected"]
    p=official_prediction(5,{"documents":d});assert len(p["evidence"])==2
def test_same_source():
    a=doc(1,"SUPPORT",.9,1);b=doc(2,"CONTRADICT",.9,2)
    a["doi"]=b["doi"]="same-doi"
    r=aggregate(apply([a,b]));assert r["decision_status"]=="SAME_SOURCE_DISAGREEMENT" and not r["conflict_detected"]
def test_retraction_and_invalid_citation():
    a=doc(1,"SUPPORT",.9,1);a["retraction_metadata_flag"]=True
    b=doc(2,"CONTRADICT",.9,2);b["citations"][0]["sentence_index"]=12
    r=apply([a,b]);assert not r[0]["accepted_for_verdict"] and not r[1]["accepted_for_verdict"]
def test_input():
    for v in ("","   ",None,"x"*2001):
        try:EvidenceEngine.validate_claim(v)
        except ValueError:continue
        raise AssertionError("Bad input accepted")
def test_no_rationale():
    a=doc(1,"SUPPORT",.99,1);a["citations"]=[]
    assert not apply([a])[0]["accepted_for_verdict"]
def test_live_document_path_fake_backend():
    class Fake:
        def rationale(self,claim,s):return np.array([.7,.3])
        def labels(self,claim,s):return np.array([[.1,.1,.8]])
    e=EvidenceEngine.__new__(EvidenceEngine);e.corpus=CORPUS;e.backend=Fake()
    docs=e.verify_documents("The treatment reduced symptoms.",[{"doc_id":1},{"doc_id":2}])
    assert docs[0]["label"]=="SUPPORT" and docs[0]["citations"][0]["sentence_index"]==0
    assert docs[1]["label"]=="NOINFO" and not docs[1]["citations"]
if __name__=="__main__":
    tests=[v for k,v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for f in tests:f();print("PASS",f.__name__)
    print(len(tests),"core checks passed")
