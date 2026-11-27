# IndexForge

Intelligent RAG Infrastructure — developer dashboard and FastAPI backend.

## Project architecture

- Frontend: React + TypeScript (TanStack Start/Router) single-page dashboard in `src/routes/index.tsx` with local view state.
- Backend: FastAPI service under `backend/` exposing document ingestion, semantic/BM25/hybrid retrieval, cross-encoder reranking, retrieval inspection and evaluation endpoints under `/api/v1`.
- Persistence: all backend state lives under `DATA_DIR` (default `backend/data`, `/data` in Docker) — originals, chunks, NumPy embeddings, ChromaDB, BM25 index, evaluation datasets and results.
- Frontend talks to the backend via `VITE_API_BASE_URL` (see `.env.example`).

## Engineering notes

- Do not edit files whose header says they are automatically generated (e.g. `src/routeTree.gen.ts`).
- Do not commit secrets; `.env` files are git-ignored, only `*.env.example` templates are tracked.
- Keep the frontend honest about backend availability: show empty/error states rather than implying data exists when the API is unreachable.
