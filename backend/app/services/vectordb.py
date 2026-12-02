"""Persistent ChromaDB index for 384-d chunk embeddings.

JSON and NumPy files remain the source of truth. This service indexes those
vectors into a local Chroma collection (default name: indexforge_chunks).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from app.core.config import Settings
from app.schemas.documents import ChunkRecord
from app.services import storage
from app.services.embeddings import load_stored_embeddings


class VectorDBError(Exception):
    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


_client: Any = None
_client_path: str | None = None


def chroma_path(settings: Settings) -> Path:
    if settings.chroma_persist_dir.strip():
        path = Path(settings.chroma_persist_dir)
        if not path.is_absolute():
            path = Path.cwd() / path
        return path
    return storage.data_root(settings) / "chroma"


def reset_chroma_client() -> None:
    global _client, _client_path
    _client = None
    _client_path = None


def get_chroma_client(settings: Settings) -> Any:
    global _client, _client_path
    path = chroma_path(settings)
    path.mkdir(parents=True, exist_ok=True)
    resolved = str(path.resolve())
    if _client is None or _client_path != resolved:
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        _client = chromadb.PersistentClient(
            path=resolved,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        _client_path = resolved
    return _client


def get_collection(settings: Settings) -> Any:
    client = get_chroma_client(settings)
    return client.get_or_create_collection(
        name=settings.chroma_collection_name,
        metadata={"hnsw:space": "cosine"},
        embedding_function=_ExternalEmbeddings(),
    )


def index_document_embeddings(
    document_id: str,
    settings: Settings,
    *,
    force: bool = False,
) -> int:
    """Insert missing (or upsert all) chunk vectors for one document. Returns inserted/upserted count."""
    chunks = storage.load_chunk_records(settings, document_id)
    if not chunks:
        raise VectorDBError("No chunks found for this document.", status_code=400)

    vectors, _index = load_stored_embeddings(settings, document_id)
    if len(vectors) != len(chunks):
        raise VectorDBError(
            "Stored embeddings do not match chunk records; generate embeddings first.",
            status_code=400,
        )

    collection = get_collection(settings)
    ids = [chunk.id for chunk in chunks]
    embeddings = np.asarray(vectors, dtype=np.float32).tolist()
    documents = [chunk.text for chunk in chunks]
    metadatas = [_metadata(chunk) for chunk in chunks]

    if force:
        collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
        return len(ids)

    existing = set(collection.get(ids=ids).get("ids") or [])
    pending = [i for i, chunk_id in enumerate(ids) if chunk_id not in existing]
    if not pending:
        return 0
    collection.add(
        ids=[ids[i] for i in pending],
        embeddings=[embeddings[i] for i in pending],
        documents=[documents[i] for i in pending],
        metadatas=[metadatas[i] for i in pending],
    )
    return len(pending)


def delete_document_embeddings(document_id: str, settings: Settings) -> int:
    """Remove all ChromaDB vectors belonging to a document. Returns deleted count."""
    collection = get_collection(settings)
    try:
        result = collection.get(where={"document_id": document_id})
        ids = result.get("ids") or []
        if ids:
            collection.delete(ids=ids)
        return len(ids)
    except Exception as exc:
        raise VectorDBError("Failed to delete document vectors from ChromaDB.", status_code=500) from exc


def sync_existing_embeddings(settings: Settings) -> int:
    """Index any NumPy-backed embeddings that are not yet in ChromaDB."""
    added = 0
    for record in storage.list_document_records(settings):
        vectors, _index = load_stored_embeddings(settings, record.id)
        if len(vectors) == 0:
            continue
        added += index_document_embeddings(record.id, settings, force=False)
    return added


def query_similar_chunks(
    query_vector: np.ndarray,
    settings: Settings,
    *,
    top_k: int = 5,
    document_id: str | None = None,
) -> list[dict[str, Any]]:
    collection = get_collection(settings)
    total = collection.count()
    if total == 0:
        return []

    vector = np.asarray(query_vector, dtype=np.float32).reshape(-1)
    if vector.shape != (settings.embedding_dimensions,):
        raise VectorDBError(
            f"Query embedding has shape {tuple(vector.shape)}; expected ({settings.embedding_dimensions},).",
            status_code=400,
        )

    kwargs: dict[str, Any] = {
        "query_embeddings": [vector.tolist()],
        "n_results": min(top_k, total),
        "include": ["documents", "metadatas", "distances"],
    }
    if document_id:
        kwargs["where"] = {"document_id": document_id}

    try:
        raw = collection.query(**kwargs)
    except Exception as exc:
        raise VectorDBError("Semantic search failed.", status_code=500) from exc

    return _parse_query_result(raw, top_k)


def _parse_query_result(raw: dict[str, Any], top_k: int) -> list[dict[str, Any]]:
    ids = (raw.get("ids") or [[]])[0]
    documents = (raw.get("documents") or [[]])[0]
    metadatas = (raw.get("metadatas") or [[]])[0]
    distances = (raw.get("distances") or [[]])[0]
    matches: list[dict[str, Any]] = []
    for chunk_id, text, metadata, distance in zip(ids, documents, metadatas, distances, strict=False):
        meta = metadata or {}
        dist = float(distance)
        matches.append(
            {
                "chunk_id": str(meta.get("chunk_id") or chunk_id),
                "document_id": str(meta.get("document_id") or ""),
                "filename": str(meta.get("filename") or ""),
                "chunk_index": int(meta.get("chunk_index") or 0),
                "text": text or "",
                "distance": dist,
                "similarity": 1.0 - dist,
            }
        )
        if len(matches) >= top_k:
            break
    return matches


def _metadata(chunk: ChunkRecord) -> dict[str, str | int]:
    return {
        "document_id": chunk.document_id,
        "chunk_id": chunk.id,
        "filename": chunk.filename,
        "chunk_index": chunk.chunk_index,
    }


class _ExternalEmbeddings:
    """Chroma embedding function stub so the default ONNX model is never downloaded."""

    def __call__(self, input: list[str]) -> list[list[float]]:
        raise VectorDBError("Embeddings must be supplied by IndexForge; Chroma embedding functions are disabled.")

    def name(self) -> str:
        return "indexforge-external"

    def is_legacy(self) -> bool:
        return False

    def supported_spaces(self) -> list[str]:
        return ["cosine", "l2", "ip"]

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)
