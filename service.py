"""FastAPI application backed by the unmodified Phase 8B CPU inference engine."""
from __future__ import annotations
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import BoundedSemaphore
from typing import Callable
import hashlib,json,logging,os,time,uuid
from fastapi import FastAPI,HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from schemas import VerifyRequest,VerifyResponse,HealthResponse

LOG=logging.getLogger("bioevidence")
BASE=Path(__file__).resolve().parent

@dataclass(frozen=True)
class Settings:
    runtime_dir:Path
    project_dir:Path=BASE
    @classmethod
    def from_env(cls):
        return cls(runtime_dir=Path(os.environ.get("BIOEVIDENCE_RUNTIME_DIR",str(BASE/"runtime"))))

def _sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(8*1024*1024),b""):h.update(b)
    return h.hexdigest()

def _must(ok,msg):
    if not ok:raise RuntimeError(msg)

def load_engine(settings):
    # Keep deployment CPU-only even when running on a GPU host.
    os.environ["CUDA_VISIBLE_DEVICES"]=""
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    os.environ["TOKENIZERS_PARALLELISM"]="false"
    from artifacts import safe
    from engine import EvidenceEngine
    import torch
    from packaging.version import Version
    _must(Version(torch.__version__.split("+")[0])>=Version("2.6"),"CPU PyTorch >=2.6 required")
    cfg=json.loads((settings.project_dir/"engine_config.json").read_text())
    expected=json.loads((settings.project_dir/"artifact_manifest.json").read_text())
    actual=json.loads((settings.runtime_dir/"artifact_manifest.json").read_text())
    _must(expected==actual and actual.get("status")=="CORE_ARTIFACTS_VALIDATED","Runtime manifest differs from Phase 8B")
    # Re-hash real runtime files on startup; no trust in stale runtime_paths.json.
    runtime_prefixes=("models/query_encoder/","models/cross_encoder/","models/rationale/","models/label/","metadata/","indexes/")
    exact={"data/corpus.jsonl","config/locked_policy.json","config/phase3_config.json","config/phase5_config.json"}
    entries=[r for r in actual["files"] if r["target"] in exact or r["target"].startswith(runtime_prefixes)]
    required=exact|{"metadata/authority_original_observed.json","indexes/document_ids.npy","indexes/bm25_index.npz",
        "indexes/bm25_vocabulary.json","indexes/medcpt_articles.faiss"}
    for name in ("query_encoder","cross_encoder","rationale","label"):
        required.add(f"models/{name}/"+("model.safetensors" if name=="query_encoder" else "pytorch_model.bin"))
        required.add(f"models/{name}/config.json")
    _must(required<={r["target"] for r in entries},"Incomplete runtime manifest")
    for r in entries:
        p=settings.runtime_dir/safe(r["target"])
        _must(p.is_file() and p.stat().st_size==r["bytes"] and _sha(p)==r["sha256"],f"Integrity check failed: {r['target']}")
    threads=int(cfg["cpu_threads"]);batch=int(cfg["batch_size"])
    _must(1<=threads<=32 and 1<=batch<=16,"Invalid CPU thread/batch configuration")
    start=time.perf_counter()
    engine=EvidenceEngine(settings.runtime_dir,metadata_mode=cfg["metadata_mode"],threads=threads,
                        batch=batch,verifier_order=cfg["verifier_order"])
    # Explicit preload avoids multiple large models being initialized during concurrent requests.
    for name in ("query_encoder","cross_encoder","rationale","label"):engine.backend._get(name)
    _must(set(engine.backend.models)=={"query_encoder","cross_encoder","rationale","label"},"Model preload incomplete")
    info={"device":"cpu","corpus_documents":len(engine.corpus),
          "loaded_models":sorted(engine.backend.models),"metadata_mode":engine.metadata_mode,
          "metadata_available":sum(bool(m.get("metadata_available")) for m in engine.meta.values()),
          "verified_runtime_files":len(entries),"artifact_manifest_sha256":_sha(settings.runtime_dir/"artifact_manifest.json"),
          "startup_model_seconds":round(time.perf_counter()-start,3),"methods":["bioevidence","cross_encoder"],
          "policy_source":"Phase 8B engine configuration and Phase 8A locked policy",
          "phase7_exact_parity":"NOT_ESTABLISHED"}
    return engine,info

def _citation_ok(c,doc_id,corpus):
    try:
        i=c["sentence_index"];d=corpus[doc_id];text=d["abstract"][i]
        return type(i) is int and 0<=i<len(d["abstract"]) and c["doc_id"]==doc_id and c["title"]==d["title"] and c["sentence_text"]==text and c["sentence_sha256"]==hashlib.sha256(text.encode()).hexdigest() and c["corpus_sentence_verified"] is True
    except (KeyError,IndexError,TypeError):return False

def create_app(settings:Settings|None=None,engine_factory:Callable|None=None):
    settings=settings or Settings.from_env()
    factory=engine_factory or load_engine
    @asynccontextmanager
    async def lifespan(app):
        app.state.ready=False
        app.state.inference_gate=BoundedSemaphore(1)
        engine,info=factory(settings)
        app.state.engine=engine;app.state.info=info;app.state.ready=True
        try:yield
        finally:
            app.state.ready=False;app.state.engine=None
    app=FastAPI(title="BioEvidence API",version="0.8.3",
        description="CPU-only biomedical claim verification against the SciFact abstract corpus. Potential inter-study conflicts require review.",lifespan=lifespan)
    # Return validation details without echoing submitted claims or arbitrary input.
    @app.exception_handler(RequestValidationError)
    async def validation_error(request,exc):
        errors=[{"loc":list(e["loc"]),"msg":e["msg"],"type":e["type"]} for e in exc.errors()]
        return JSONResponse(status_code=422,content={"detail":errors})
    @app.get("/",tags=["service"])
    def root():return {"service":"BioEvidence","docs":"/docs","verify":"/api/v1/verify"}
    @app.get("/health",response_model=HealthResponse,tags=["service"])
    def health():return {"status":"ok"}
    @app.get("/ready",response_model=HealthResponse,responses={503:{"model":HealthResponse}},tags=["service"])
    def ready():
        if not getattr(app.state,"ready",False):
            return JSONResponse(status_code=503,content={"status":"not_ready","service":"BioEvidence"})
        return {"status":"ready"}
    @app.get("/api/v1/capabilities",tags=["service"])
    def capabilities():
        if not getattr(app.state,"ready",False):raise HTTPException(503,"Model service not ready")
        return {**app.state.info,"labels":["SUPPORT","CONTRADICT","NOINFO"],"max_claim_characters":2000,
                "max_concurrent_inferences":1,"retrieval_top_k":3,
                "authority_formula":{"normalized_ce":.7,"study_authority":.2,"temporal":.1},
                "scope":"SciFact corpus only; not clinical advice."}
    @app.post("/api/v1/verify",response_model=VerifyResponse,tags=["verification"],
        responses={429:{"description":"Inference slot busy; retry later"},503:{"description":"Service not ready"},500:{"description":"Verification failed"}})
    def verify(request:VerifyRequest):
        if not getattr(app.state,"ready",False):raise HTTPException(503,"Model service not ready")
        gate=app.state.inference_gate
        if not gate.acquire(blocking=False):raise HTTPException(429,"Inference busy; retry later",headers={"Retry-After":"5"})
        rid=str(uuid.uuid4());start=time.perf_counter()
        try:
            report=app.state.engine.verify(request.claim,method=request.method)
            _must(report["claim"]==request.claim and report["method"]==request.method,"Claim/method mismatch")
            for d in report["documents"]:
                _must(all(_citation_ok(c,d["doc_id"],app.state.engine.corpus) for c in d["citations"]),"Citation integrity failure")
            result={**report,"request_id":rid,"api_elapsed_ms":(time.perf_counter()-start)*1000}
            if not request.include_retrieval_trace:result["retrieval"]=None
            return VerifyResponse.model_validate(result)
        except Exception as exc:
            # Never expose stack traces, absolute paths, or claim text to clients.
            LOG.error("Verification failed request_id=%s error_type=%s",rid,type(exc).__name__)
            raise HTTPException(500,detail={"message":"Verification failed","request_id":rid}) from None
        finally:gate.release()
    return app

app=create_app()
