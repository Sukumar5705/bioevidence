## Docker Validation Results

BioEvidence was successfully built and tested in a CPU-only
Google Cloud Shell environment.

| Validation | Result |
|---|---|
| Docker image build | Passed |
| Core, API and regression tests | 39/39 passed |
| Live-model integration tests | 5/5 passed |
| Runtime artifact integrity | Passed |
| Containerized FastAPI | Passed |
| Claim verification request | Passed |
| Total automated tests | 44/44 passed |

The validation completed without GPU acceleration.

The observed end-to-end latency for one CPU smoke-test
claim was approximately 31.73 seconds.

This latency is not the average latency of the 300-claim
SciFact development benchmark.

Full execution evidence:
[evaluation/docker/docker-validation.log](evaluation/docker/docker-validation.log)

## CI Environment Note

GitHub-hosted Actions runners were unavailable during
the validation attempt. The same Docker packaging was
therefore validated using Google Cloud Shell.

## Phase 11J — Corrected CPU Docker Validation

Validated on 1 January 2027 using Google Cloud Shell.

| Validation | Result |
|---|---:|
| Docker image build | Passed |
| Fast regression tests | 40/40 |
| Live integration tests | 5/5 |
| Total tests | 45/45 |
| Runtime files verified | 36 |
| Corpus documents | 5,183 |
| Models loaded | 4 |
| Exit code | 0 |

The corrected inference engine uses evidence-first
input formatting for both RoBERTa verification stages.

### Validation artifacts

- [Docker validation log](validation/phase11j/docker-validation.txt)
- [API response](validation/phase11j/api-response.json)
- [Validation status](validation/phase11j/validation_status.json)
- [Technical report](docs/BioEvidence_Technical_Report.pdf)

