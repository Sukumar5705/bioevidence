"""BioEvidence CPU live inference. No benchmark predictions or gold labels are read here."""
from __future__ import annotations
from pathlib import Path
from collections import Counter
from threading import RLock
import csv, hashlib, json, math, re, time
import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

LABELS=("CONTRADICT","NOINFO","SUPPORT")
TOKEN_RE=re.compile(r"(?u)[^\W_]+")
FEATURE_RE=re.compile(r"[a-zA-Z0-9]+(?:[-_][a-zA-Z0-9]+)*")
def read_json(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def read_jsonl(p):
    with Path(p).open(encoding="utf-8") as f: return [json.loads(s) for s in f if s.strip()]
def sha_text(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def tokens(s):
    return {t for raw in FEATURE_RE.findall(s) if (t:=raw.casefold().replace("-","").replace("_","")) not in ENGLISH_STOP_WORDS and len(t)>1}
def markers(s):
    return {r.casefold().replace("-","").replace("_","") for r in FEATURE_RE.findall(s)
            if r[0].isalpha() and any(c.isdigit() for c in r)}
def same_publication(a,b):
    return a["doc_id"]==b["doc_id"] or any(a.get(k) and b.get(k) and
        str(a[k]).strip().casefold()==str(b[k]).strip().casefold() for k in ("pmid","doi"))
def rrf(sparse_ids,dense_ids,k=60):
    scores={}
    for hits in (sparse_ids,dense_ids):
        for r,i in enumerate(hits,1):
            i=int(i); scores[i]=scores.get(i,0.)+1./(k+r)
    return sorted(scores, key=lambda i:(-scores[i],i)),scores
def authority_rank(ce_rows,meta):
    # Original formula recovered from the saved training-claim retrieval/authority scores.
    lo=min(x["ce_logit"] for x in ce_rows);hi=max(x["ce_logit"] for x in ce_rows)
    docs=[]
    for x in ce_rows:
        m=meta[x["doc_id"]]
        relevance=(x["ce_logit"]-lo)/(hi-lo) if hi>lo else .5
        score=.7*relevance+.2*float(m["authority_score"])+.1*float(m["temporal_score"])
        docs.append({**x,**m,"normalized_relevance":relevance,"authority_ranking_score":score})
    return sorted(docs,key=lambda x:(-x["authority_ranking_score"],x["ce_rank"],x["doc_id"]))
def citation(doc,i,p):
    s=doc["abstract"][i]
    return dict(doc_id=int(doc["doc_id"]),title=doc["title"],sentence_index=int(i),
                sentence_text=s,sentence_sha256=sha_text(s),rationale_probability=float(p),
                corpus_sentence_verified=True)
def check_citation(c,corpus):
    try:
        d=corpus[int(c["doc_id"])]; i=c["sentence_index"]
        return (type(i) is int and 0<=i<len(d["abstract"]) and
                c["sentence_text"]==d["abstract"][i] and
                c["sentence_sha256"]==sha_text(d["abstract"][i]))
    except (KeyError,ValueError,TypeError,IndexError): return False
def accept_documents(claim,documents,policy,idf,unknown_idf,corpus):
    out=[]; q=tokens(claim); claim_markers=markers(claim)
    for raw in documents:
        d=dict(raw); label=d["label"]
        shared=q & tokens(" ".join(c["sentence_text"] for c in d["citations"]))
        total=sum(idf.get(t,unknown_idf) for t in q)
        overlap=sum(idf.get(t,unknown_idf) for t in shared)/total if total else 0.
        missing=claim_markers-markers(d["title"]+" "+" ".join(c["sentence_text"] for c in d["citations"]))
        required=min(1.,(policy["support_threshold"] if label=="SUPPORT" else policy["contradict_threshold"])
                     +policy["rank_penalty"]*(d["rank"]-1))
        if policy["preserve_first"] and d["rank"]==1: required=0.
        reasons=[]
        if not d["citations"]: reasons.append("NO_SELECTED_RATIONALE")
        if any(int(c["doc_id"])!=d["doc_id"] or not check_citation(c,corpus) for c in d["citations"]):
            reasons.append("INVALID_CORPUS_CITATION")
        if label not in ("SUPPORT","CONTRADICT"): reasons.append("MODEL_NOINFO")
        if d.get("retraction_metadata_flag",False): reasons.append("RETRACTION_FLAG")
        conf=d["model_confidence"]
        if conf is None or not math.isfinite(conf) or conf<required: reasons.append("LOW_LABEL_CONFIDENCE")
        if overlap<policy["minimum_overlap"]: reasons.append("LOW_LEXICAL_COVERAGE")
        if policy["require_marker_match"] and missing: reasons.append("CLAIM_MARKER_NOT_FOUND")
        d.update(lexical_coverage=overlap,shared_claim_terms=sorted(shared),missing_marker_tokens=sorted(missing),
                 required_label_confidence=required if label!="NOINFO" else None,
                 accepted_for_verdict=not reasons,rejection_reasons=reasons)
        out.append(d)
    return out
def aggregate(docs):
    s=[d for d in docs if d["accepted_for_verdict"] and d["label"]=="SUPPORT"]
    c=[d for d in docs if d["accepted_for_verdict"] and d["label"]=="CONTRADICT"]
    pairs=[]
    for a in s:
        for b in c:
            if same_publication(a,b): continue
            shared=sorted(set(a["shared_claim_terms"])&set(b["shared_claim_terms"]))
            marker_ok=not a["missing_marker_tokens"] and not b["missing_marker_tokens"]
            pairs.append(dict(support_doc_id=a["doc_id"],contradict_doc_id=b["doc_id"],
                 shared_claim_terms=shared,both_marker_matches=marker_ok,
                 context_signal="SHARED_CLAIM_TERMS" if len(shared)>=2 and marker_ok else "CONTEXT_ALIGNMENT_UNCERTAIN",
                 status="POTENTIAL_CONFLICT_REQUIRES_HUMAN_REVIEW"))
    if s and c: verdict,status="NOINFO","CONFLICT_ABSTAIN" if pairs else "SAME_SOURCE_DISAGREEMENT"
    elif s: verdict,status="SUPPORT","SUPPORTING_EVIDENCE_FOUND"
    elif c: verdict,status="CONTRADICT","CONTRADICTING_EVIDENCE_FOUND"
    else: verdict,status="NOINFO","INSUFFICIENT_ACCEPTED_EVIDENCE"
    return dict(verdict=verdict,decision_status=status,conflict_detected=bool(pairs),conflict_pairs=pairs,
                supporting_document_ids=[d["doc_id"] for d in s],contradicting_document_ids=[d["doc_id"] for d in c])
def official_prediction(claim_id,report):
    # Keep document evidence even when the aggregate claim verdict abstains for an inter-study conflict.
    return {"id":int(claim_id),"evidence":{str(d["doc_id"]):{"label":d["label"],
      "sentences":[c["sentence_index"] for c in d["citations"]]} for d in report["documents"]
      if d["accepted_for_verdict"]}}
def neutral(d):
    return dict(title=d["title"],authority_score=.5,temporal_score=.5,study_design="unknown",
                publication_year=None,pmid=None,doi=None,source_url=None,external_metadata_verified=False,
                retraction_metadata_flag=False,metadata_available=False,metadata_source="neutral_unknown")
def load_metadata(root,corpus,mode):
    data={i:neutral(d) for i,d in corpus.items()}
    observed=read_json(root/"metadata/authority_original_observed.json")
    for key,m in observed.items():
        i=int(key);need(i in corpus and m["title"]==corpus[i]["title"],"Metadata title/ID mismatch")
        data[i]={**data[i],**m,"metadata_source":"original_observed" if m.get("metadata_available") else "neutral_unknown"}
    if mode=="enriched":
        p=root/"metadata/authority_4b.csv";need(p.is_file(),"Enriched metadata unavailable in Phase 8A.")
        with p.open(encoding="utf-8-sig",newline="") as f:
            seen=set()
            for m in csv.DictReader(f):
                i=int(m["doc_id"]);need(i in corpus and i not in seen and m["title"]==corpus[i]["title"],"Invalid 4B metadata")
                seen.add(i)
                for k in ("authority_score","temporal_score"): m[k]=float(m[k])
                for k in ("external_metadata_verified","retraction_metadata_flag"): m[k]=m[k].casefold()=="true"
                m["publication_year"]=int(float(m["publication_year"])) if m["publication_year"] else None
                m["retraction_metadata_flag"]=m["retraction_metadata_flag"] or data[i].get("retraction_metadata_flag",False)
                data[i]={**data[i],**m,"doc_id":i,"metadata_source":"phase4b_enriched","metadata_available":True}
    elif mode!="original_observed": raise ValueError("metadata_mode must be original_observed or enriched")
    for m in data.values():
        need(all(math.isfinite(float(m[k])) and 0<=float(m[k])<=1 for k in ("authority_score","temporal_score")),"Invalid authority/temporal score")
    return data

class TorchBackend:
    def __init__(self,root,threads=4,batch=4,verifier_order="claim_first"):
        import torch
        from transformers import AutoModel,AutoModelForSequenceClassification,AutoTokenizer
        self.torch=torch; self.root=Path(root); self.batch=int(batch); self.models={}; self.tok={}
        self.cls=AutoModelForSequenceClassification;self.encoder=AutoModel;self.tokenizer=AutoTokenizer
        need(verifier_order in ("claim_first","evidence_first"),"Invalid verifier pair order")
        self.order=verifier_order
        torch.set_num_threads(threads)
    def _get(self,name):
        if name not in self.models:
            folder=self.root/"models"/name
            tok=self.tokenizer.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False)
            cls=self.encoder if name=="query_encoder" else self.cls
            model,info=cls.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False,
                output_loading_info=True,torch_dtype=self.torch.float32)
            missing=[k for k in info.get("missing_keys",[]) if not k.endswith(("position_ids","token_type_ids"))]
            need(not missing and not info.get("mismatched_keys") and not info.get("error_msgs"),f"Model load mismatch {name}: {info}")
            model.to("cpu").eval(); self.tok[name]=tok;self.models[name]=model
        return self.tok[name],self.models[name]
    def _forward(self,name,first,second=None,maxlen=512,dimension=1):
        tok,model=self._get(name); allout=[]
        for start in range(0,len(first),self.batch):
            a=first[start:start+self.batch]; b=second[start:start+self.batch] if second is not None else None
            enc=tok(a,b,padding=True,truncation=True,max_length=maxlen,return_tensors="pt")
            with self.torch.inference_mode():
                o=model(**enc)
                v=o.last_hidden_state[:,0,:] if name=="query_encoder" else o.logits
                v=v.cpu().numpy()
            need(v.shape==(len(a),dimension) and np.isfinite(v).all(),f"Invalid forward output {name}")
            allout.append(v)
        return np.concatenate(allout,axis=0) if allout else np.empty((0,dimension),dtype=np.float32)
    @staticmethod
    def softmax(x):
        z=np.exp(x-x.max(axis=1,keepdims=True));return z/z.sum(axis=1,keepdims=True)
    def query(self,claim):
        return self._forward("query_encoder",[claim],maxlen=64,dimension=768)
    def cross(self,claim,docs):
        text=[d["title"]+" "+" ".join(d["abstract"]) for d in docs]
        return self._forward("cross_encoder",[claim]*len(docs),text,dimension=1).ravel()
    def _verify_logits(self,name,claim,text,dim):
        mode = 'evidence_first' if name=="rationale" else 'evidence_first'
        a,b=[claim]*len(text),text
        if mode.startswith("evidence"): a,b=b,a
        if mode not in ("claim_first","evidence_first"):
            tok,_=self._get(name)
            sep=tok.sep_token * (2 if "double" in mode else 1)
            a=[x+sep+y for x,y in zip(a,b)]
            b=None
        return self._forward(name,a,b,dimension=dim)

    def join_evidence(self,sentences):
        mode = 'space'
        if mode=="space": return " ".join(sentences)
        tok,_=self._get("label")
        return (tok.sep_token*(2 if mode=="double_sep" else 1)).join(sentences)
    def rationale(self,claim,sentences):
        return self.softmax(self._verify_logits("rationale",claim,sentences,2))[:,1] if sentences else np.empty(0)
    def labels(self,claim,evidence):
        return self.softmax(self._verify_logits("label",claim,evidence,3)) if evidence else np.empty((0,3))

class EvidenceEngine:
    def __init__(self,root,metadata_mode="original_observed",backend=None,threads=4,batch=4,verifier_order="claim_first"):
        import faiss
        self.root=Path(root);self.lock=RLock();self.metadata_mode=metadata_mode
        self.policy=read_json(self.root/"config/locked_policy.json")
        cfg=read_json(self.root/"config/phase3_config.json")
        verify=read_json(self.root/"config/phase5_config.json")
        need(cfg["retrieval_candidates"]==50 and cfg["reranking_candidates"]==20 and cfg["rrf_k"]==60,"Unsupported Phase3 config")
        need(verify["label_order"]==["CONTRADICT","NOT_ENOUGH_INFO","SUPPORT"] and verify["rationale_threshold"]==.5 and verify["retrieval_top_k"]==3,"Unsupported Phase5 config")
        rows=read_jsonl(self.root/"data/corpus.jsonl")
        self.corpus={int(d["doc_id"]):d for d in rows}
        self.ids=np.load(self.root/"indexes/document_ids.npy",allow_pickle=False)
        self.vocab=read_json(self.root/"indexes/bm25_vocabulary.json")
        self.bm=sparse.load_npz(self.root/"indexes/bm25_index.npz").tocsr()
        self.index=faiss.read_index(str(self.root/"indexes/medcpt_articles.faiss"))
        need(len(rows)==len(self.corpus)==len(self.ids)==5183 and set(self.ids.tolist())==set(self.corpus),"Corpus/ID mismatch")
        need(self.bm.shape==(5183,len(self.vocab)) and self.index.ntotal==5183 and self.index.d==768 and self.index.metric_type==faiss.METRIC_INNER_PRODUCT,"Index mismatch")
        faiss.omp_set_num_threads(threads)
        self.meta=load_metadata(self.root,self.corpus,metadata_mode)
        counts=Counter()
        for d in rows: counts.update(tokens(d["title"]+" "+" ".join(d["abstract"])))
        self.idf={t:math.log((len(rows)+1)/(n+1))+1 for t,n in counts.items()}
        self.unknown_idf=math.log(len(rows)+1)+1
        self.backend=backend if backend is not None else TorchBackend(self.root,threads,batch,verifier_order)
    @staticmethod
    def validate_claim(claim):
        if not isinstance(claim,str) or not claim.strip() or len(claim.strip())>2000:
            raise ValueError("Claim must be a nonempty string of at most 2000 characters.")
        return claim.strip()
    def retrieve(self,claim):
        start=time.perf_counter()
        cols=sorted({self.vocab[t] for t in TOKEN_RE.findall(claim.casefold()) if t in self.vocab})
        # Sparse matrix multiplication reproduces original binary query vector.
        q=sparse.csr_matrix((np.ones(len(cols),dtype=self.bm.dtype),([0]*len(cols),cols)),shape=(1,self.bm.shape[1]))
        scores=(q@self.bm.T).toarray().ravel()
        so=np.lexsort((self.ids,-scores))[:50]; bm_ids=[int(self.ids[i]) for i in so]
        t_bm=time.perf_counter()
        v=np.ascontiguousarray(self.backend.query(claim),dtype=np.float32)
        need(v.shape==(1,768) and np.isfinite(v).all(),"Invalid query vector")
        # IndexFlatIP: no normalization. Retrieve all for explicit ID tie-breaking.
        ds,di=self.index.search(v,len(self.ids))
        need(np.isfinite(ds).all() and (di>=0).all(),"Invalid FAISS search")
        dense_ids=[int(self.ids[i]) for i in di[0]]
        dense_ids=[i for _,i in sorted(zip(ds[0].tolist(),dense_ids),key=lambda x:(-x[0],x[1]))][:50]
        t_dense=time.perf_counter()
        fused,rs=rrf(bm_ids,dense_ids)
        candidate_ids=fused[:20]
        logits=self.backend.cross(claim,[self.corpus[i] for i in candidate_ids])
        need(len(logits)==len(candidate_ids) and np.isfinite(logits).all(),"Invalid cross-encoder logits")
        pairs=sorted(zip(candidate_ids,map(float,logits)),key=lambda x:(-x[1],-rs[x[0]],x[0]))
        ce=[dict(doc_id=i,ce_logit=x,ce_rank=r,rrf_score=rs[i]) for r,(i,x) in enumerate(pairs,1)]
        return dict(bm25_ids=bm_ids,dense_ids=dense_ids,rrf_ids=fused[:50],cross_encoder=ce,
                    latency_ms=dict(bm25=(t_bm-start)*1000,dense=(t_dense-t_bm)*1000,
                                    fusion_cross_encoder=(time.perf_counter()-t_dense)*1000))
    def verify_documents(self,claim,ranked):
        # All sentence probabilities are calculated from scratch. Preserve selected
        # sentences in corpus order; no top-3 cap before label prediction.
        strings=[]; spans=[]
        for c in ranked:
            s=self.corpus[c["doc_id"]]["abstract"];spans.append((len(strings),len(s)));strings.extend(s)
        probs=self.backend.rationale(claim,strings)
        need(len(probs)==len(strings) and np.isfinite(probs).all() and ((probs>=0)&(probs<=1)).all(),"Bad rationale scores")
        docs=[];evidences=[];label_indices=[]
        for rank,(candidate,(offset,n)) in enumerate(zip(ranked,spans),1):
            d=self.corpus[candidate["doc_id"]]
            cites=[citation(d,j,probs[offset+j]) for j in range(n) if probs[offset+j]>.5]
            for c in cites:
                c.update({k:candidate.get(k) for k in ("pmid","doi","source_url","external_metadata_verified")})
            doc={**candidate,"rank":rank,"title":d["title"],"citations":cites,
                 "label":"NOINFO","model_confidence":None}
            if cites:
                label_indices.append(len(docs));evidences.append(self.backend.join_evidence([c["sentence_text"] for c in cites]) if hasattr(self.backend,"join_evidence") else " ".join(c["sentence_text"] for c in cites))
            docs.append(doc)
        lp=self.backend.labels(claim,evidences)
        need(lp.shape==(len(evidences),3) and np.isfinite(lp).all() and ((lp>=0)&(lp<=1)).all(),"Invalid label outputs")
        for i,p in zip(label_indices,lp):
            k=int(np.argmax(p));docs[i].update(label=LABELS[k],model_confidence=float(p[k]),
                  label_probabilities={lab:float(v) for lab,v in zip(LABELS,p)})
        return docs
    def verify(self,claim,method="bioevidence"):
        claim=self.validate_claim(claim)
        if method not in ("bioevidence","cross_encoder"): raise ValueError("Unknown method")
        with self.lock:
            start=time.perf_counter();r=self.retrieve(claim)
            t=time.perf_counter()
            if method=="bioevidence": ranked=authority_rank(r["cross_encoder"],self.meta)
            else: ranked=[{**x,**self.meta[x["doc_id"]]} for x in r["cross_encoder"]]
            docs=self.verify_documents(claim,ranked[:3]); t2=time.perf_counter()
            docs=accept_documents(claim,docs,self.policy,self.idf,self.unknown_idf,self.corpus)
            result=aggregate(docs)
            return {"claim":claim,"method":method,"metadata_mode":self.metadata_mode,
                "documents":docs,"retrieval":r,**result,"latency_ms":{**r["latency_ms"],
                "authority_and_verification":(t2-t)*1000,"policy_conflict":(time.perf_counter()-t2)*1000,
                "end_to_end":(time.perf_counter()-start)*1000},
                "limitations":["Corpus-only verification; NOINFO does not mean false.",
                "Potential conflicts require human review of study comparability.",
                "Authority scores are study-design/temporal heuristics, not clinical certainty."]}
