# BioEvidence — CPU FastAPI

Runs the actual Phase 8B engine with validated Phase 8A artifact files.
This is a local research/assessment API, not clinical advice.
No external network model calls, no stored prediction lookups.

## Setup
Use a Python environment compatible with the versions in requirements.txt.
Install a supported CPU-only PyTorch >=2.6 separately (using the official
PyTorch CPU wheel index for your platform), then install dependencies:
    python -m pip install -r requirements.txt

If runtime/ was not included in this archive, restore the real model files:
    python artifacts.py --input-root ./inputs --checkpoint ./BioEvidence_Phase_08A_Checkpoint.zip --out ./runtime
For a lightweight Phase 8A checkpoint, ./inputs must contain the three
original model dataset folders (bioevidence-phase2-cpu, bioevidence-phase3-cpu,
bioevidence-phase5-cpu). Use your authorized downloaded copies. For a full
Phase 8A checkpoint no separate models are needed. Always use the matching
Phase 8A manifest; the API verifies all runtime hashes on startup.

## Start
    python -m uvicorn service:app --host 127.0.0.1 --port 8000 --workers 1
The default runtime directory is project/runtime. Alternatively set
BIOEVIDENCE_RUNTIME_DIR to an absolute runtime path. Wait for model preload.
Do not use --reload or multiple workers with large CPU models.

## API
    GET /health
    GET /ready
    GET /api/v1/capabilities
    POST /api/v1/verify
    GET /docs
    GET /openapi.json

Example request:
    {"claim":"A new biomedical claim.","method":"bioevidence","include_retrieval_trace":true}

Methods: bioevidence (authority-ranked) and cross_encoder (hybrid CE).
Response includes document rankings, original sentence citations, model
confidence, authority/temporal scores, claim verdict and potential conflicts.
Model confidence is not clinical certainty. Unknown metadata is neutral.
A conflict abstention does not erase opposing document evidence.

## Tests
    python -m pip install -r requirements-dev.txt
    python -m pytest -q test_core.py test_api.py

These tests exercise logic and the HTTP contract with fixtures. The Kaggle
Phase 8C notebook separately exercises the actual model-backed Uvicorn
service. See results/real_api_status.json and results/live_api_responses.json.
No public deployment or authentication is configured. Add security,
observability, resource limits and deployment review before exposing it.
Phase 7 exact parity is not established by these smoke tests.
