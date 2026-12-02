# IndexForge — Intelligent RAG Infrastructure

## 1. Project Overview

IndexForge is an end-to-end Retrieval-Augmented Generation (RAG) platform that lets users upload documents, retrieve relevant information using multiple retrieval strategies, inspect retrieval behaviour stage by stage, evaluate retrieval quality with labelled datasets, and generate grounded AI answers with source citations. It ships as a FastAPI backend plus a React/TypeScript dashboard, fully runnable with Docker Compose.

## 2. Problem Statement

Building a production-grade RAG pipeline requires stitching together document parsing, chunking, embeddings, vector storage, keyword indexing, result fusion, reranking and answer generation — and there is no easy way to *see* or *measure* why a retrieval pipeline returns what it does. IndexForge packages the entire stack behind one API and dashboard so retrieval quality can be inspected and evaluated, not just trusted.

## 3. Solution Summary

IndexForge ingests PDF, DOCX and TXT documents, extracts and chunks text, generates 384-dimensional sentence embeddings, and indexes them in persistent ChromaDB storage alongside a BM25 keyword index. It exposes four retrieval strategies — semantic, BM25, hybrid RRF and hybrid + cross-encoder rerank — through a REST API and a dashboard with a **Retrieval Inspector** (every pipeline leg and score, side by side), an **Evaluation Lab** (labelled datasets scored with Precision@K, Recall@K and MRR), and **Ask IndexForge** (grounded LLM answers with inline citations and PDF export). All retrieval models run locally on CPU; only the optional LLM call uses an external provider.

## 4. Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic |
| Frontend | React, TypeScript, Vite, TanStack Start/Router, Tailwind CSS, Radix UI |
| Vector database | ChromaDB (persistent) |
| Embeddings | Sentence Transformers — `all-MiniLM-L6-v2` (384 dims) |
| Keyword retrieval | BM25 (`rank-bm25`) |
| Hybrid retrieval | Reciprocal Rank Fusion (RRF, k=60) |
| Reranking | Cross-Encoder — `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| LLM integration | Groq API via OpenAI-compatible chat-completions client — configured model `openai/gpt-oss-120b` |
| Document parsing | PyMuPDF (PDF), python-docx (DOCX), plain text |
| PDF reports | ReportLab |
| Deployment | Docker, Docker Compose |
| Testing | Pytest, TypeScript checks (`tsc --noEmit`) |

## 5. Project Structure

```
index-forge-explorer/
├── Dockerfile                  # Frontend production image (Nitro node-server)
├── docker-compose.yml          # Frontend + backend orchestration, volumes, healthchecks
├── .env.example                # Frontend/Compose env template
├── package.json                # Frontend dependencies and scripts
├── vite.config.ts              # Vite + TanStack Start config
├── src/
│   ├── routes/
│   │   ├── index.tsx            # Dashboard: Overview, Documents, Search, Ask,
│   │   │                        #   Retrieval Inspector, Evaluation
│   │   └── __root.tsx           # Root route, metadata, error boundary
│   ├── lib/api.ts               # API base URL helper (VITE_API_BASE_URL)
│   ├── components/ui/           # Reusable UI components (shadcn-style)
│   └── start.ts                 # TanStack Start middleware
├── backend/
│   ├── Dockerfile               # Backend image (CPU-only PyTorch, pip retries)
│   ├── requirements.txt         # Python dependencies
│   ├── .env.example             # Backend env template
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, router
│   │   ├── core/config.py       # Settings (env-driven)
│   │   ├── api/routes/          # documents, search, ask, evaluations, health
│   │   ├── schemas/             # Pydantic request/response models
│   │   └── services/            # ingestion, embeddings, vectordb, bm25,
│   │                            # hybrid, reranking, inspection, evaluation,
│   │                            # llm, answer, pdf_report
│   └── tests/                   # pytest suite
└── README.md                    # This file
```

## 6. Setup Instructions

### Prerequisites

- **Docker Desktop** with Docker Compose (recommended path), **or**
- Python 3.12+ and Node.js 20+ for local development
- ~4 GB free disk and ~4 GB RAM (models run on CPU)
- Internet connection for the first build (packages + Hugging Face model weights)

### Docker (recommended)

```sh
git clone https://github.com/Parabellum28/index-forge-explorer.git
cd index-forge-explorer

# Optional — all settings have working defaults
cp .env.example .env
cp backend/.env.example backend/.env

docker compose up --build
```

| Service | URL |
|---|---|
| Frontend dashboard | http://localhost:3000 |
| Backend API | http://localhost:8001 |
| Health check | http://localhost:8001/health |
| API docs (Swagger) | http://localhost:8001/docs |

The first build downloads Python dependencies and Hugging Face model weights; subsequent starts reuse the `indexforge-hf-cache` volume.

### Local development

**Backend** (from `backend/`):

```sh
python -m venv venv
venv\Scripts\activate            # Windows — source venv/bin/activate on macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --port 8001 --reload
```

> On Windows, install CPU-only PyTorch first to avoid multi-GB CUDA wheels:
> `pip install torch --index-url https://download.pytorch.org/whl/cpu`

**Frontend** (from repo root, second terminal):

```sh
npm install
cp .env.example .env             # VITE_API_BASE_URL=http://localhost:8001
npm run dev
```

Dashboard: http://localhost:3000

### Configuration

All variables are optional — defaults work out of the box.

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8001` | Browser-facing backend URL (baked in at build time) |
| `CORS_ORIGINS` | `:3000`, `:5173`, `:8080` origins | Allowed browser origins |
| `DATA_DIR` | `data` (`/data` in Docker) | Originals, chunks, embeddings, ChromaDB, BM25, eval data |
| `EMBEDDING_MODEL` / `EMBEDDING_DIMENSIONS` | `all-MiniLM-L6-v2` / `384` | Embedding model |
| `RRF_K` | `60` | RRF fusion constant |
| `RERANK_MODEL` / `RERANK_CANDIDATE_LIMIT` | `cross-encoder/ms-marco-MiniLM-L-6-v2` / `20` | Reranker |
| `LLM_API_KEY` | *(empty)* | Required for Ask IndexForge |
| `LLM_BASE_URL` / `LLM_MODEL` | provider default / `openai/gpt-oss-120b` (Groq) | Chat model |
| `LLM_TIMEOUT_SECONDS` / `LLM_MAX_CONTEXT_CHARS` | `30` / `12000` | LLM limits |

## 7. Deployment

IndexForge deploys as two Docker Compose services:

- **`backend`** — FastAPI on port `8001`, persistent volume `indexforge-data` mounted at `/data` (originals, chunks, NumPy embeddings, ChromaDB, BM25 index, evaluation datasets/results) and `indexforge-hf-cache` for model weights. Healthcheck on `/health`, `restart: unless-stopped`.
- **`frontend`** — Nitro node-server on port `3000`, waits for a healthy backend, receives `VITE_API_BASE_URL` as a build arg.

```sh
docker compose up -d          # start detached
docker compose ps             # status + health
docker compose logs -f backend
docker compose down           # stop, keep data
docker compose down -v        # stop AND delete volumes (all data lost)
```

All documents, indexes and models survive restarts and rebuilds because they live in named volumes, not images.

## 8. Demo Video

> _Demo video link to be added._

Suggested flow: upload a PDF → run a Search query → inspect the same query in Retrieval Inspector → collect it into an Evaluation dataset, label ground truth → run the Evaluation Lab and compare all four strategies → ask the same question in Ask IndexForge and export the PDF report.

## 9. Features

- **Document ingestion** — PDF, DOCX and TXT upload with text extraction, cleaning and chunking (800 characters, 120-character overlap).
- **Dense embeddings** — 384-dimensional Sentence Transformer vectors persisted as NumPy files and indexed in ChromaDB.
- **Semantic Search** — vector similarity retrieval, best for paraphrases and conceptual questions.
- **BM25 keyword search** — sparse lexical retrieval with a persisted, signature-validated index, best for names, IDs and jargon.
- **Hybrid retrieval** — Reciprocal Rank Fusion of semantic + BM25 legs.
- **Cross-encoder reranking** — optional `ms-marco-MiniLM-L-6-v2` rerank of the fused candidate pool.
- **Retrieval Inspector** — every pipeline leg (semantic, keyword, hybrid, final) with ranks and raw scores, plus copyable chunk IDs.
- **Evaluation Lab** — labelled ground-truth datasets (create, upload JSON, edit questions, relabel chunks, delete), run comparisons of Semantic / BM25 / Hybrid RRF / Hybrid + Rerank scored with **Precision@K, Recall@K and MRR**, per-query and aggregate, with ground-truth warnings for stale labels.
- **Ask IndexForge** — grounded answers over retrieved context with inline `[n]` citations, a sources panel, copy-to-clipboard and PDF report export.
- **Live system status** — dashboard shows real API health, document and chunk counts.

## 10. Technical Architecture

```mermaid
flowchart LR
    subgraph Client["Browser"]
        UI["React + TypeScript dashboard<br/>TanStack Start/Router + Vite"]
    end

    subgraph Backend["FastAPI backend :8001"]
        API["REST API /api/v1"]
        DOC["Document service<br/>PDF/DOCX/TXT → chunks"]
        EMB["Embedding service<br/>Sentence Transformers"]
        SEM["Semantic search<br/>ChromaDB vector index"]
        BM25["Keyword search<br/>rank-bm25"]
        HYB["Hybrid retrieval<br/>Reciprocal Rank Fusion"]
        RR["Cross-Encoder reranker"]
        LLM["LLM service<br/>OpenAI-compatible chat API (Groq)"]
        PDF["PDF report<br/>ReportLab"]
        EV["Evaluation service<br/>P@K / R@K / MRR"]
    end

    subgraph Storage["Persistent volumes"]
        DATA["indexforge-data<br/>originals, chunks, embeddings,<br/>ChromaDB, BM25, eval data"]
        HF["indexforge-hf-cache<br/>Hugging Face models"]
    end

    UI -->|HTTP /api/v1| API
    API --> DOC --> EMB --> SEM
    API --> BM25
    API --> HYB --> SEM
    HYB --> BM25
    API --> RR
    API --> LLM
    API --> PDF
    API --> EV
    SEM & BM25 & EV --> DATA
    EMB & RR --> HF
```

**Retrieval pipeline:** a query fans out to semantic (ChromaDB k-NN over 384-dim embeddings) and BM25 legs, is fused with Reciprocal Rank Fusion (`score = Σ 1/(k + rank)`), optionally reranked by the cross-encoder over the top candidate pool, and finally truncated to top-K. The Evaluation Lab runs this pipeline for all four strategy variants and scores results against labelled relevant chunk IDs.

## 11. Testing

Backend tests (from `backend/` with the venv activated):

```sh
python -m pytest -q
```

Frontend type check and production build (from repo root):

```sh
npx tsc --noEmit
npm run build
```

The suite covers metric definitions, dataset CRUD (create, append, update, delete, 404s), label resolution (canonical IDs, truncated prefixes, missing IDs), evaluation runs across all four strategies, the full inspector → collect → label → run → aggregate workflow, document ingestion and the Ask pipeline.

## 12. References

- Robertson & Zaragoza, *The Probabilistic Relevance Framework: BM25 and Beyond* — BM25 ranking function.
- Cormack, Clarke & Buettcher, *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods* — RRF fusion.
- Reimers & Gurevych, *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks* — `all-MiniLM-L6-v2` embeddings.
- Nguyen et al., *MS MARCO Passage Ranking* / `cross-encoder/ms-marco-MiniLM-L-6-v2` — reranking model.
- Lewis et al., *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* — RAG paradigm.
- [FastAPI](https://fastapi.tiangolo.com/) · [ChromaDB](https://www.trychroma.com/) · [Sentence Transformers](https://www.sbert.net/) · [rank-bm25](https://github.com/dorianbrown/rank_bm25) · [Groq API](https://console.groq.com/docs) · [TanStack Start](https://tanstack.com/start) · [Tailwind CSS](https://tailwindcss.com/) · [Docker](https://www.docker.com/)

## 13. Acknowledgements

Built as a technical project for the **CloudCosmos Technologies LLP** hackathon. Thanks to the open-source communities behind FastAPI, ChromaDB, Sentence Transformers, rank-bm25, Hugging Face, Groq and the React/TanStack ecosystem.
