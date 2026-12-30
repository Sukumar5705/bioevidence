Run python -m pytest -q for the fast suite. Live tests are skipped by default.
For real CPU inference set BIO_RUN_LIVE=1 and BIOEVIDENCE_RUNTIME_DIR to the matching runtime folder.
Run python -m pytest -q test_live.py. See README.md for runtime preparation.
The repeated corpus sentence checks consistency only. Accuracy requires the separate benchmark.
No model files are included in this source archive.