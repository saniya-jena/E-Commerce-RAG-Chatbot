FROM python:3.14-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/model-cache SENTENCE_TRANSFORMERS_HOME=/app/model-cache \
    HOST=0.0.0.0 PORT=8000 DEBUG=false EMBEDDING_CACHE_PATH=/app/runtime-cache/semantic_embeddings.npz
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 appuser
COPY src ./src
COPY data/raw ./data/raw
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2', cache_folder='/app/model-cache')" \
    && mkdir -p /app/runtime-cache && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["sh", "-c", "uvicorn src.api.main:app --host 0.0.0.0 --port ${PORT}"]
