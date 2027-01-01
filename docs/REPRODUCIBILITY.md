# Reproduction guide

## 1. Runtime

Use the repository root. For the private Kaggle runtime, authenticate with an authorized account. In Cloud Shell use a temporary working directory with sufficient space for the approximately 3.6 GB runtime, its compressed archive and Docker layers. Keep credentials out of Git.

```bash
python3 -m venv /tmp/bio-runtime-venv
source /tmp/bio-runtime-venv/bin/activate
python -m pip install kaggle
read -rsp "Kaggle token: " KAGGLE_API_TOKEN
echo
export KAGGLE_API_TOKEN
kaggle datasets download -d galigopuram/bioevidence-phase10-runtime -p . --unzip
unset KAGGLE_API_TOKEN
sha256sum runtime/artifact_manifest.json
python3 verify_docker.py
```

Expected manifest SHA256 is 2af28a1acffd29d37d79586c4cdf2806c893c8e1c7d5ecf7722401726af50de7. The container reads runtime/ as UID 10001. Check directory traversal and read permissions. If access is restricted, request the matching archive from the repository owner. CPU Docker uses Python 3.11, PyTorch 2.8.0 CPU and requirements-docker.txt. The service runs one worker bound to loopback port 8000. Wait for readiness before calling the endpoint.

## 2. Score existing predictions

Use the original SciFact repository with its evaluator dependencies installed in a separate compatible environment. Follow [upstream setup](https://github.com/allenai/scifact) and [model commands](https://github.com/allenai/scifact/blob/master/doc/model.md). From BioEvidence run the following after fetching the upstream data.

```bash
export SCI=/absolute/path/to/scifact
export PYTHONPATH="$SCI:${PYTHONPATH:-}"
mkdir -p /tmp/scifact-scores
for file in evaluation/historical/predictions/dev_*.jsonl evaluation/phase11i/predictions/*_{raw,locked}.jsonl; do
  test -f "$file" || continue
  python "$SCI/verisci/evaluate/pipeline.py" --gold "$SCI/data/claims_dev.jsonl" \
    --corpus "$SCI/data/corpus.jsonl" --prediction "$file" \
    --output "/tmp/scifact-scores/$(basename "$file" .jsonl).json" || exit 1
done
```

For fresh baseline inference use upstream TF-IDF top 3, SciFact rationale RoBERTa, FEVER/SciFact label RoBERTa and merge_predictions.py. Preserve the upstream evidence-first sequence order. The historical six variants include RRF, CE, study-only, temporal-only and full ranking alongside the baseline. The training protocol, fold assignments, metrics and predictions are in evaluation/historical/cross_validation. Re-scoring these predictions does not retrain the original ten checkpoints.

## 3. Reproduce the GPU comparison

Use notebooks/BioEvidence_Phase_11I_Runtime_Parity_GPU.ipynb with the original Phase 1 SciFact data and source, bioevidence-phase5-final, bioevidence-phase-09-checkpoint and bioevidence-phase10-runtime datasets. The archival notebook uses the original Phase 9 engine to diagnose formatting. The API uses the subsequently corrected engine. The development file comes from SciFact data. Use a GPU and execute cells in order. The run saves BioEvidence_Phase_11I_Checkpoint.zip. The later calibration notebooks are exploratory. Early training source and external model artifacts require access separately.

## 4. Import the original run

From the repository root run python3 scripts/import_11i.py ~/BioEvidence_Phase_11I_Checkpoint.zip. The importer checks the recorded run fingerprint, 900 requests, six prediction files, ID coverage and official score consistency. It adds final_ablation.csv with top-3 retrieval micro F1, official metrics, claim macro F1, timing and locked conflict counts. The fingerprint check intentionally ties this importer to the reported run. Store independent reruns separately.

The earlier 11H GPU files are diagnostic only. Use the corrected Phase 11I summary for deployment comparisons and the subsequent Phase 11J validation status for CPU tests. No test-set accuracy is claimed.
