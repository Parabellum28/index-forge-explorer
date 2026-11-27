# IndexForge Backend

FastAPI service for IndexForge retrieval infrastructure.

## Run

The frontend expects the API at `http://localhost:8001` (see `VITE_API_BASE_URL` in the repo-root `.env.example`).

```sh
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
uvicorn app.main:app --port 8001 --reload
```

Health check: `GET http://localhost:8001/health`

## Test

```sh
python -m pytest -q
```

## Configuration

Copy `.env.example` to `.env` and adjust as needed. Key settings:

- `DATA_DIR` — root for originals, chunks, embeddings, ChromaDB, BM25 and evaluation data (default `data/`)
- `EMBEDDING_MODEL` / `EMBEDDING_DIMENSIONS` — Sentence Transformers model (default `all-MiniLM-L6-v2`, 384)
- `CHROMA_PERSIST_DIR` — optional ChromaDB path override (default `<DATA_DIR>/chroma`)
- `RRF_K` — Reciprocal Rank Fusion constant (default `60`)
- `RERANK_MODEL` / `RERANK_CANDIDATE_LIMIT` — cross-encoder reranker (default `cross-encoder/ms-marco-MiniLM-L-6-v2`, `20`)
- `CORS_ORIGINS` — comma-separated allowed origins

## API overview

- `POST /api/v1/documents/upload` — ingest PDF/DOCX/TXT
- `GET /api/v1/documents` — list documents
- `POST /api/v1/documents/{id}/embeddings` — generate embeddings
- `POST /api/v1/search/semantic` — semantic search
- `POST /api/v1/search/keyword` — BM25 keyword search
- `POST /api/v1/search/hybrid` — RRF hybrid search (`rerank` flag optional)
- `POST /api/v1/search/inspect` — full pipeline inspection
- `POST /api/v1/evaluations/datasets`, `GET /api/v1/evaluations/datasets` — evaluation datasets
- `POST /api/v1/evaluations/run` — run evaluation (Precision@K, Recall@K, MRR)
