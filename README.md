# BioEvidence

Biomedical claim verification over 5,183 SciFact abstracts. Each response links the verdict to document IDs, sentence indices and original text. Accepted studies with opposing labels trigger a potential conflict for review.

[Technical report](docs/BioEvidence_Technical_Report.pdf) · [Markdown](docs/TECHNICAL_REPORT.md) · [Ten examples](docs/VERIFICATION_EXAMPLES.md) · [Reproduction guide](docs/REPRODUCIBILITY.md) · [Docker validation](validation/phase11j/validation_status.json)

## Corrected benchmark

All 300 labeled development claims, one Tesla T4, FP32. Each inference produces both unfiltered (raw) and filtered (locked) predictions. Time covers both outputs. The standard baseline uses raw TF-IDF + RoBERTa. Compare rows within each policy to isolate retrieval differences.

|Retrieval|Policy|Abstract label F1|Abstract + rationale F1|Sentence F1|Claim macro F1|Mean seconds|
|---|---|---:|---:|---:|---:|---:|
|TF-IDF|Raw|.5206|.5000|.4825|.6588|.6361|
|Hybrid + CE|Raw|.5471|.5202|.5087|.6467|1.2913|
|Full|Raw|.5496|.5225|.5121|.6475|1.3006|
|TF-IDF|Locked|.5210|.5030|.4750|.6365|.6361|
|Hybrid + CE|Locked|.5858|.5646|.5295|.6708|1.2913|
|Full|Locked|.5926|.5714|.5366|.6718|1.3006|

[Final ablation CSV](evaluation/phase11i/final_ablation.csv)

The corrected top-3 retrieval micro F1 was 26.15% for TF-IDF and 32.64% for both hybrid variants (+6.49 percentage points). Each hybrid found 181 of 209 annotated documents versus 145 for TF-IDF. Equal hit counts can include different documents. The locked policy flagged 2 TF-IDF claims and 5 claims per hybrid method for review. These counts measure potential conflicts, with no independent conflict labels.

The locked full system reduced false SUPPORT from 25 to 15 among 112 NOINFO claims versus raw full. It missed one more contradiction rationale. Development refinements are exploratory. Historical five-fold mean abstract+rationale F1 was .4664 for TF-IDF, .4947 for hybrid + CE and .4917 for full.

## Run with Docker

Use a Linux environment with Docker Compose and Python 3. Obtain the matching [runtime dataset](https://www.kaggle.com/datasets/galigopuram/bioevidence-phase10-runtime) with authorized access. Extract the runtime folder alongside compose.yaml. Model files stay outside Git.

```bash
git clone https://github.com/Sukumar5705/bioevidence.git
cd bioevidence
# Place the extracted runtime/ here before continuing
test -f runtime/artifact_manifest.json
python3 verify_docker.py
docker compose up -d
docker compose logs --tail=30 api
```

Wait until GET /ready returns ready. Swagger is available at http://127.0.0.1:8000/docs.

```bash
curl -fsS http://127.0.0.1:8000/ready
curl -fsS http://127.0.0.1:8000/api/v1/capabilities
curl -fsS http://127.0.0.1:8000/api/v1/verify \
  -H 'Content-Type: application/json' \
  -d '{"claim":"ALDH1 expression is associated with better breast cancer outcomes.","method":"bioevidence","include_retrieval_trace":true}'
docker compose down
```

[Recorded response](validation/phase11j/api-response.json) returns CONTRADICT and cites document 45638119. Supported API methods are bioevidence and cross_encoder. TF-IDF is available in the evaluation notebook. NOINFO means insufficient or conflicting accepted evidence. Research use only.

## Implementation and tests

- engine.py performs MedCPT FAISS and BM25 retrieval, reciprocal rank fusion, cross-encoder scoring, authority ranking, evidence-first RoBERTa verification and conflict checks.
- service.py and schemas.py implement the HTTP service and request/response validation.
- python3 verify_docker.py --build-only runs the CPU image build and fast tests without runtime files. The full command also runs model-backed tests and HTTP verification. The January 1 validation passed 40 fast and 5 live tests.
- [Historical predictions](evaluation/historical/predictions) and [five-fold outputs](evaluation/historical/cross_validation) support the original analysis. [Phase 11I](evaluation/phase11i) contains corrected results. Phase 11H is retained only for the earlier runtime diagnosis.
