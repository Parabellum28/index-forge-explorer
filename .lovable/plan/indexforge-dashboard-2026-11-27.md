# IndexForge dashboard

## Build
- Replace the template home screen with a compact, responsive developer dashboard for IndexForge.
- Provide Overview, Documents, Search, Retrieval Inspector, and Evaluation views through a small sidebar.
- Keep API-driven content empty until connected; show status without invented system data, collections, retrieved chunks, scores, or evaluation metrics.
- Let users choose PDF, DOCX, and TXT files locally, clearly labeling them as not uploaded.
- Keep a single FastAPI base URL setting at `http://localhost:8000`; do not make backend calls or add authentication, persistence, or dependencies.

## Design and verification
- Define a dark navy and electric-blue semantic design system with compact technical typography and restrained motion.
- Reuse existing UI primitives and icons; keep the first screen responsive and verify the preview and project diagnostics.
