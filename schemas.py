"""API contract: versioned, typed request and evidence responses."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Method=Literal["bioevidence","cross_encoder"]
Label=Literal["SUPPORT","CONTRADICT","NOINFO"]
class StrictModel(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)

class VerifyRequest(StrictModel):
    claim:str=Field(min_length=1,max_length=2000,strict=True,description="One biomedical claim, not a URL or medical advice request.")
    method:Method="bioevidence"
    include_retrieval_trace:bool=Field(default=False,strict=True)
    @field_validator("claim")
    @classmethod
    def clean_claim(cls,v):
        v=v.strip()
        if not v:raise ValueError("Claim must not be blank")
        return v

class Citation(StrictModel):
    doc_id:int
    title:str
    sentence_index:int=Field(ge=0)
    sentence_text:str
    sentence_sha256:str=Field(pattern=r"^[a-f0-9]{64}$")
    rationale_probability:float=Field(ge=0,le=1)
    corpus_sentence_verified:bool
    pmid:str|int|None=None
    doi:str|None=None
    source_url:str|None=None
    external_metadata_verified:bool|None=None

class DocumentEvidence(BaseModel):
    # Keep only public API fields. Phase 4B metadata has additional internal columns.
    model_config=ConfigDict(extra="ignore",allow_inf_nan=False)
    doc_id:int
    rank:int=Field(ge=1,le=3)
    title:str
    label:Label
    model_confidence:float|None=Field(default=None,ge=0,le=1)
    label_probabilities:dict[Label,float]|None=None
    accepted_for_verdict:bool
    rejection_reasons:list[str]
    required_label_confidence:float|None=Field(default=None,ge=0,le=1)
    citations:list[Citation]
    ce_logit:float
    ce_rank:int=Field(ge=1,le=20)
    rrf_score:float=Field(ge=0)
    normalized_relevance:float|None=Field(default=None,ge=0,le=1)
    authority_ranking_score:float|None=Field(default=None,ge=0,le=1)
    authority_score:float=Field(ge=0,le=1)
    temporal_score:float=Field(ge=0,le=1)
    study_design:str
    publication_year:int|None=None
    pmid:str|int|None=None
    doi:str|None=None
    source_url:str|None=None
    external_metadata_verified:bool|None=None
    retraction_metadata_flag:bool
    metadata_available:bool
    metadata_source:str
    lexical_coverage:float=Field(ge=0,le=1.000000001)
    shared_claim_terms:list[str]
    missing_marker_tokens:list[str]

class ConflictPair(StrictModel):
    support_doc_id:int
    contradict_doc_id:int
    shared_claim_terms:list[str]
    both_marker_matches:bool
    context_signal:Literal["SHARED_CLAIM_TERMS","CONTEXT_ALIGNMENT_UNCERTAIN"]
    status:Literal["POTENTIAL_CONFLICT_REQUIRES_HUMAN_REVIEW"]

class RerankedCandidate(StrictModel):
    doc_id:int
    ce_logit:float
    ce_rank:int
    rrf_score:float

class RetrievalTrace(StrictModel):
    bm25_ids:list[int]
    dense_ids:list[int]
    rrf_ids:list[int]
    cross_encoder:list[RerankedCandidate]
    latency_ms:dict[str,float]

class VerifyResponse(StrictModel):
    request_id:str
    claim:str
    method:Method
    metadata_mode:Literal["original_observed","enriched"]
    verdict:Label
    decision_status:str
    documents:list[DocumentEvidence]=Field(min_length=3,max_length=3)
    conflict_detected:bool
    conflict_pairs:list[ConflictPair]
    supporting_document_ids:list[int]
    contradicting_document_ids:list[int]
    latency_ms:dict[str,float]
    api_elapsed_ms:float=Field(ge=0)
    retrieval:RetrievalTrace|None=None
    limitations:list[str]

    @model_validator(mode="after")
    def consistent(self):
        docs=self.documents
        if len({d.doc_id for d in docs})!=3 or [d.rank for d in docs]!=[1,2,3]:
            raise ValueError("Inconsistent result document order")
        for d in docs:
            if any(c.doc_id!=d.doc_id or not c.corpus_sentence_verified for c in d.citations):
                raise ValueError("Invalid citation association")
            if d.accepted_for_verdict and (not d.citations or d.label=="NOINFO" or d.retraction_metadata_flag or d.rejection_reasons):
                raise ValueError("Invalid accepted evidence")
        support=[d.doc_id for d in docs if d.accepted_for_verdict and d.label=="SUPPORT"]
        contra=[d.doc_id for d in docs if d.accepted_for_verdict and d.label=="CONTRADICT"]
        if support!=self.supporting_document_ids or contra!=self.contradicting_document_ids:
            raise ValueError("Inconsistent accepted evidence lists")
        expected="SUPPORT" if support and not contra else "CONTRADICT" if contra and not support else "NOINFO"
        if self.verdict!=expected or self.conflict_detected!=bool(self.conflict_pairs):
            raise ValueError("Inconsistent claim/conflict verdict")
        if any(p.support_doc_id not in support or p.contradict_doc_id not in contra or p.support_doc_id==p.contradict_doc_id for p in self.conflict_pairs):
            raise ValueError("Invalid conflict pair")
        if self.retrieval is not None:
            r=self.retrieval
            if any(len(x)!=50 or len(set(x))!=50 for x in (r.bm25_ids,r.dense_ids,r.rrf_ids)):
                raise ValueError("Invalid retrieval length")
            if len(r.cross_encoder)!=20 or len({x.doc_id for x in r.cross_encoder})!=20:
                raise ValueError("Invalid reranking trace")
        return self

class HealthResponse(StrictModel):
    status:Literal["ok","ready","not_ready"]
    service:str="BioEvidence"
