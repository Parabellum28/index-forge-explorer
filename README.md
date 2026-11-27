# IndexForge

Intelligent RAG Infrastructure — a developer dashboard and FastAPI backend for document ingestion, semantic/BM25/hybrid retrieval, cross-encoder reranking, retrieval inspection and retrieval-quality evaluation.

## Features

- **Overview** — system status and document collections.
- **Documents** — upload PDF, DOCX and TXT files; persisted originals, chunks and embeddings.
- **Search** — semantic, keyword (BM25) and hybrid (RRF) retrieval with optional cross-encoder reranking.
- **Retrieval Inspector** — similarity scores, source metadata and reranking results.
- **Evaluation** — Precision@K, Recall@K and MRR metrics across all four retrieval strategies.

Built with React, TypeScript and TanStack Start on the frontend; FastAPI, ChromaDB, NumPy and Sentence Transformers on the backend. Components are reusable and responsive.

## Docker

Run the full stack (frontend + backend) with Docker Compose:

```sh
cp .env.example .env   # optional; defaults work for local use
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8001 (`/health`, `/docs`)

`VITE_API_BASE_URL` is baked into the frontend image at build time — set it in `.env` before building if the backend is reachable under a different origin.

### Persistence

Two named volumes keep all state across container restarts:

- `indexforge-data` → `DATA_DIR=/data` (originals, chunks, NumPy embeddings, ChromaDB, BM25 index, evaluation datasets/results)
- `indexforge-hf-cache` → `HF_HOME=/hf-cache` (Sentence Transformers / Cross-Encoder model downloads)

### Individual images

```sh
docker build -t indexforge-backend ./backend
docker build -t indexforge-frontend .
```

The backend image listens on port 8001; the frontend image serves the Nitro node-server bundle on port 3000.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```
