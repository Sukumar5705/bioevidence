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
