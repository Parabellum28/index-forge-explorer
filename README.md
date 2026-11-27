# IndexForge — Intelligent RAG Infrastructure

IndexForge is a self-hosted retrieval-augmented generation (RAG) infrastructure with a developer dashboard. It ingests PDF, DOCX and TXT documents, chunks and embeds them, and exposes four retrieval strategies — semantic, BM25 keyword, hybrid RRF and cross-encoder reranking — plus a retrieval inspector and an evaluation lab for measuring Precision@K, Recall@K and MRR.

**Problem it solves:** building a production-grade RAG pipeline requires stitching together document parsing, vector storage, keyword indexes, fusion and reranking. IndexForge packages all of that behind a single FastAPI backend and a clean React dashboard, with all state persisted locally.

**Key capabilities**

- Document ingestion for PDF, DOCX and TXT with text extraction, cleaning and chunking
- Dense semantic search via Sentence Transformers (`all-MiniLM-L6-v2`) + ChromaDB
- Sparse keyword search via BM25 (`rank-bm25`)
- Hybrid retrieval via Reciprocal Rank Fusion (RRF)
- Cross-encoder reranking (`cross-encoder/ms-marco-MiniLM-L-6-v2`)
- Retrieval Inspector showing every pipeline leg and score
- Evaluation Lab with labelled datasets and Precision@K / Recall@K / MRR metrics
- Fully local persistence — no external services or API keys required

---

## Prerequisites

- **Git**
- **Docker Desktop** with **Docker Compose** (recommended setup path)
- **~4 GB free disk** for images, Python dependencies and ML model weights
- **~4 GB RAM** recommended (models run on CPU)
- **Internet connection** for the first build — it downloads Python packages and Hugging Face model weights

For local (non-Docker) development you additionally need **Python 3.12+** and **Node.js 20+** with npm.

---

## Quick Start — Docker (recommended)

### 1. Clone the repository

```sh
git clone https://github.com/Parabellum28/index-forge-explorer.git
cd index-forge-explorer
```

### 2. Environment configuration

Two `.env.example` templates exist:

- **`.env.example`** (repo root) — frontend-facing variables, read by Docker Compose at build/run time
- **`backend/.env.example`** — backend settings, used only when running the backend outside Docker

**No environment variables are mandatory** — every setting has a working default. Copy the templates if you want to customise:

PowerShell (Windows):

```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
```

macOS / Linux:

```sh
cp .env.example .env
cp backend/.env.example backend/.env
```

Key variables (all optional):

| Variable | File | Default | Purpose |
|---|---|---|---|
| `VITE_API_BASE_URL` | `.env` | `http://localhost:8001` | Browser-facing backend URL, baked into the frontend image at build time |
| `CORS_ORIGINS` | `.env` / `backend/.env` | includes `:3000`, `:5173`, `:8080` | Comma-separated origins allowed to call the API |
| `DATA_DIR` | `backend/.env` | `data` (`/data` in Docker) | Root for originals, chunks, embeddings, ChromaDB, BM25 and evaluation data |
| `EMBEDDING_MODEL` | `backend/.env` | `all-MiniLM-L6-v2` | Sentence Transformers model |
| `EMBEDDING_DIMENSIONS` | `backend/.env` | `384` | Embedding vector size |
| `RRF_K` | `backend/.env` | `60` | Reciprocal Rank Fusion constant |
| `RERANK_MODEL` | `backend/.env` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-encoder reranker |
| `RERANK_CANDIDATE_LIMIT` | `backend/.env` | `20` | Candidates sent to the reranker |

> **Note:** `backend/.env` is only read by a locally-run backend. Inside Docker, configuration comes from `docker-compose.yml` environment variables.

### 3. Start the application

```sh
docker compose up --build
```

The **first build takes a while** — it installs Python dependencies (including CPU-only PyTorch) and the frontend toolchain. The first semantic/reranking request additionally downloads model weights from Hugging Face into the `indexforge-hf-cache` volume; subsequent starts reuse the cache.

### 4. Access the application

| Service | URL |
|---|---|
| Frontend dashboard | http://localhost:3000 |
| Backend API | http://localhost:8001 |
| API health check | http://localhost:8001/health |
| Swagger / OpenAPI docs | http://localhost:8001/docs |

---

## Features and Usage

All features are available from the dashboard at http://localhost:3000.

### Documents

Open **Documents**, choose a `.pdf`, `.docx` or `.txt` file and upload. The backend extracts text, cleans it, chunks it, generates embeddings and indexes into ChromaDB + BM25. The document list refreshes after each successful upload — a document only appears as indexed once the backend confirms it.

### Search

Open **Search** and enter a query. Choose a strategy:

- **Semantic** — dense vector similarity (best for paraphrases and conceptual questions)
- **Keyword (BM25)** — exact term matching (best for names, IDs, jargon)
- **Hybrid** — Reciprocal Rank Fusion of both; toggle **rerank** to apply the cross-encoder on top

Adjust **top-K** (default 5) and run. Results show source filename, chunk text, chunk index and retrieval scores.

Example queries:

- `What are the educational qualifications required for recruitment?`
- `application fee last date`
- `selection process interview`

### Retrieval Inspector

Open **Retrieval Inspector**, enter a query and inspect every pipeline leg side by side — semantic matches, BM25 matches, fused RRF ranking and (optionally) reranked order — with all intermediate scores.

### Evaluation Lab

Open **Evaluation**, create a labelled dataset (a name plus queries with expected relevant chunk IDs — copy chunk IDs from Search or Inspector results), then run an evaluation. Results show Precision@K, Recall@K and MRR per query and aggregated across all four strategies: semantic, BM25, hybrid RRF and hybrid + rerank.

---

## Local Development Setup

Use this when hacking on the code instead of running Docker. You need **Python 3.12+** and **Node.js 20+**.

### Backend

```powershell
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
uvicorn app.main:app --port 8001 --reload
```

Copy `backend/.env.example` to `backend/.env` to customise settings (all optional — defaults work).

> **Windows / CPU-only PyTorch:** `sentence-transformers` pulls in PyTorch. To avoid multi-GB CUDA wheels on Windows, install the CPU build first:
>
> ```powershell
> pip install torch --index-url https://download.pytorch.org/whl/cpu
> pip install -r requirements.txt
> ```

Verify: `GET http://localhost:8001/health` should return `{"status":"ok",...}`.

### Frontend

In a second terminal, from the repo root:

```powershell
npm install
```

Create `.env` from `.env.example` (default `VITE_API_BASE_URL=http://localhost:8001` already points at the local backend):

```powershell
Copy-Item .env.example .env   # Windows
# cp .env.example .env        # macOS / Linux
```

```powershell
npm run dev
```

The dashboard runs at http://localhost:3000 (TanStack Start dev default) and calls the backend at `localhost:8001`.

---

## Docker Management

```sh
docker compose up --build          # start (build images first)
docker compose up -d               # start detached
docker compose ps                  # container status + health
docker compose logs -f backend     # follow backend logs
docker compose logs -f frontend    # follow frontend logs
docker compose down                # stop and remove containers
docker compose down -v             # stop AND DELETE persistent volumes (see warning)
docker compose up --build backend  # rebuild one service
docker compose restart backend     # restart without rebuilding
```

### Persistent volumes

| Volume | Mount | Contents |
|---|---|---|
| `indexforge-data` | `/data` in backend | Uploaded originals, chunks, NumPy embeddings, ChromaDB index, BM25 index, evaluation datasets and results |
| `indexforge-hf-cache` | `/hf-cache` in backend | Downloaded Hugging Face model weights (embedding + reranker) |

All documents, indexes and models **survive container restarts and rebuilds** because they live in these named volumes, not in the images.

> ⚠️ `docker compose down -v` **permanently deletes both volumes** — all uploaded documents, indexes and cached models. Use plain `docker compose down` to stop while keeping data.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `docker compose` command not found | Install/launch **Docker Desktop** and ensure Compose v2 is enabled (`docker compose version`). |
| `port is already allocated` (3000 or 8001) | Another process uses the port. Stop it, or remap in `docker-compose.yml` (`"3001:3000"`) and update `VITE_API_BASE_URL`/`CORS_ORIGINS` accordingly. |
| Backend container `unhealthy` | Check `docker compose logs backend`. First start can be slow while models download; healthcheck has a 15s start period and 3 retries. |
| First search/embedding request hangs | Normal — the embedding model (~90 MB) downloads from Hugging Face on first use into `indexforge-hf-cache`. Check logs for download progress. |
| `ModuleNotFoundError: sentence_transformers` | You are running an old backend image. Rebuild: `docker compose up --build backend`. |
| Frontend shows API errors / empty data | Verify backend is healthy (`curl http://localhost:8001/health`) and `VITE_API_BASE_URL` matches the published backend port. If you changed it, rebuild the frontend image — the URL is baked in at build time. |
| Upload fails with 400/415 | Only `.pdf`, `.docx` and `.txt` are accepted; check the file extension and that the request is `multipart/form-data`. |
| CORS errors in browser console | The request origin isn't in `CORS_ORIGINS`. Add it (e.g. `http://localhost:5173` for local dev) in `.env` or `backend/.env` and restart. |
| pip install fails during Docker build | The Dockerfile retries 3× with 300s timeouts. On restricted networks, pre-pull images or retry `docker compose build backend`. |
| Out of memory during model load | Models run on CPU; ~4 GB RAM recommended. Close other heavy apps or increase Docker Desktop memory allocation. |

---

## Architecture and Technology Stack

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
    API --> EV
    SEM & BM25 & EV --> DATA
    EMB & RR --> HF
```

**Stack**

- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic
- **ML/NLP:** Sentence Transformers (`all-MiniLM-L6-v2` embeddings, `cross-encoder/ms-marco-MiniLM-L-6-v2` reranker), PyTorch CPU
- **Storage/retrieval:** ChromaDB (vector index), NumPy (embedding persistence), `rank-bm25` (keyword index), custom RRF fusion
- **Document parsing:** PyMuPDF (PDF), python-docx (DOCX), plain text
- **Frontend:** React 19, TypeScript, TanStack Start/Router, Vite, Nitro (node-server), Tailwind CSS, Radix UI, TanStack Query
- **Infrastructure:** Docker, Docker Compose, multi-stage Dockerfiles

---

## Testing

Backend tests (from `backend/`, with the venv activated):

```powershell
python -m pytest -q
```

Frontend type check and production build (from repo root):

```powershell
npx tsc --noEmit
npm run build
```

---

## Repository Structure

```
index-forge-explorer/
├── Dockerfile                  # Frontend production image (Nitro node-server)
├── docker-compose.yml          # Frontend + backend orchestration, volumes, healthchecks
├── .dockerignore               # Frontend image exclusions
├── .env.example                # Frontend/Compose env template
├── package.json                # Frontend dependencies and scripts
├── vite.config.ts              # Vite + TanStack Start config
├── src/
│   ├── routes/
│   │   ├── index.tsx            # Dashboard: Overview, Documents, Search, Inspector, Evaluation
│   │   └── __root.tsx           # Root route, metadata, error boundary
│   ├── lib/api.ts               # API base URL helper (VITE_API_BASE_URL)
│   ├── components/ui/           # Reusable UI components (shadcn-style)
│   └── start.ts                 # TanStack Start middleware (CSRF, error page)
├── backend/
│   ├── Dockerfile               # Backend image (CPU-only PyTorch, pip retries)
│   ├── .dockerignore
│   ├── requirements.txt         # Python dependencies
│   ├── .env.example             # Backend env template
│   ├── README.md                # Backend-specific docs
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, router
│   │   ├── core/config.py       # Settings (env-driven)
│   │   ├── api/routes/          # documents, search, evaluations, health
│   │   ├── schemas/             # Pydantic request/response models
│   │   └── services/            # ingestion, embeddings, chroma, bm25,
│   │                            # hybrid, reranking, inspection, evaluation
│   └── tests/                   # pytest suite
└── README.md                    # This file
```

---

## Security and Contributing

- **Never commit `.env` files, private keys, API credentials or model caches.** `.gitignore` already excludes `.env`, `backend/.env`, `node_modules/`, `venv/`, `backend/data/` and build outputs — keep it that way.
- Use the `.env.example` files as configuration templates; they contain defaults only, no secrets.
- IndexForge requires **no API keys** — all models run locally.

**Reporting bugs / contributing:** open an issue on the [GitHub repository](https://github.com/Parabellum28/index-forge-explorer) describing the problem, or submit a pull request. Please include reproduction steps and relevant logs (`docker compose logs backend` / `frontend`).
- **Never commit `.env` files, private keys, API credentials or model caches.** `.gitignore` already excludes `.env`, `backend/.env`, `node_modules/`, `venv/`, `backend/data/` and build outputs — keep it that way.
- Use the `.env.example` files as configuration templates; they contain defaults only, no secrets.
- IndexForge requires **no API keys** — all models run locally.

**Reporting bugs / contributing:** open an issue on the [GitHub repository](https://github.com/Parabellum28/index-forge-explorer) describing the problem, or submit a pull request. Please include reproduction steps and relevant logs (`docker compose logs backend` / `frontend`).
