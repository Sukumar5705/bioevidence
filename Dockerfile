FROM python:3.11-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" TOKENIZERS_PARALLELISM=false BIOEVIDENCE_RUNTIME_DIR=/runtime OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates && rm -rf /var/lib/apt/lists/* && useradd -m -u 10001 appuser
COPY requirements-docker.txt .
RUN python -m pip install --no-cache-dir torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu && python -m pip install --no-cache-dir -r requirements-docker.txt && python -m pip check
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
COPY engine.py service.py schemas.py artifacts.py engine_config.json artifact_manifest.json ./
COPY test_core.py test_api.py test_regression.py test_live.py pytest.ini ./
USER 10001
RUN python -c "import torch,faiss,transformers; assert torch.version.cuda is None" && python -m pytest -p no:cacheprovider -q test_core.py test_api.py test_regression.py
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=600s --retries=4 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready',timeout=4)"
CMD ["python","-m","uvicorn","service:app","--host","0.0.0.0","--port","8000","--workers","1"]
