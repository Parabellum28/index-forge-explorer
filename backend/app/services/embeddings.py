"""Local embedding generation for ingested chunks.

Model: all-MiniLM-L6-v2 (override with EMBEDDING_MODEL)
Dimensions: 384 (override with EMBEDDING_DIMENSIONS)
Storage: float32 NumPy arrays in data/embeddings/{document_id}.npy
         plus aligned metadata JSON (vectors are never stored as strings)
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

import numpy as np

from app.core.config import Settings
from app.schemas.documents import ChunkRecord
from app.schemas.embeddings import EmbeddingChunkStatus, EmbeddingResponse
from app.services import storage


class EmbeddingError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _create_sentence_transformer(model_name: str) -> Any:
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


@lru_cache(maxsize=1)
def _load_sentence_transformer(model_name: str) -> Any:
    return _create_sentence_transformer(model_name)


def get_embedding_model(settings: Settings) -> Any:
    """Load the Sentence Transformer once and reuse it."""
    return _load_sentence_transformer(settings.embedding_model)


def reset_embedding_model() -> None:
    _load_sentence_transformer.cache_clear()


def embedding_vector_path(settings: Settings, document_id: str):
    return storage.embeddings_dir(settings) / f"{document_id}.npy"


def embedding_index_path(settings: Settings, document_id: str):
    return storage.embeddings_dir(settings) / f"{document_id}.json"


def load_stored_embeddings(
    settings: Settings, document_id: str
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    vector_path = embedding_vector_path(settings, document_id)
    index_path = embedding_index_path(settings, document_id)
    if not vector_path.exists() or not index_path.exists():
        empty = np.empty((0, settings.embedding_dimensions), dtype=np.float32)
        return empty, []
    vectors = np.load(vector_path)
    index = json.loads(index_path.read_text(encoding="utf-8"))
    return vectors, list(index.get("chunks", []))


def embed_document(
    document_id: str,
    settings: Settings,
    *,
    force: bool = False,
) -> EmbeddingResponse:
    if storage.load_document_record(settings, document_id) is None:
        raise EmbeddingError("Document not found.", status_code=404)

    chunks = storage.load_chunk_records(settings, document_id)
    if not chunks:
        raise EmbeddingError("No chunks found for this document.", status_code=400)

    stored_vectors, stored_index = load_stored_embeddings(settings, document_id)
    stored_by_chunk_id = {
        item["chunk_id"]: stored_vectors[row]
        for row, item in enumerate(stored_index)
        if row < len(stored_vectors)
    }

    pending: list[ChunkRecord] = []
    statuses: list[EmbeddingChunkStatus] = []
    for chunk in chunks:
        already_embedded = chunk.id in stored_by_chunk_id
        if already_embedded and not force:
            statuses.append(_status(chunk, "skipped"))
            continue
        pending.append(chunk)
        statuses.append(_status(chunk, "created"))

    if pending:
        encoded = _encode_chunks(pending, settings)
        for chunk, vector in zip(pending, encoded, strict=True):
            stored_by_chunk_id[chunk.id] = vector

    ordered_vectors = np.stack(
        [np.asarray(stored_by_chunk_id[chunk.id], dtype=np.float32) for chunk in chunks],
        axis=0,
    )
    index_payload = {
        "model": settings.embedding_model,
        "dimensions": settings.embedding_dimensions,
        "chunks": [
            {
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "filename": chunk.filename,
                "file_type": chunk.file_type,
                "chunk_index": chunk.chunk_index,
                "total_chunks": chunk.total_chunks,
            }
            for chunk in chunks
        ],
    }
    _persist(settings, document_id, ordered_vectors, index_payload)
    _index_in_chroma(document_id, settings, force=force)

    return EmbeddingResponse(
        document_id=document_id,
        model=settings.embedding_model,
        dimensions=settings.embedding_dimensions,
        embedded_count=sum(1 for item in statuses if item.status == "created"),
        skipped_count=sum(1 for item in statuses if item.status == "skipped"),
        chunks=statuses,
    )


def encode_texts(texts: list[str], settings: Settings) -> np.ndarray:
    if not texts:
        return np.empty((0, settings.embedding_dimensions), dtype=np.float32)
    model = get_embedding_model(settings)
    raw = model.encode(texts, convert_to_numpy=True)
    vectors = np.asarray(raw, dtype=np.float32)
    if vectors.ndim == 1:
        vectors = np.expand_dims(vectors, axis=0)
    if vectors.shape != (len(texts), settings.embedding_dimensions):
        raise EmbeddingError(
            f"Embedding model produced shape {tuple(vectors.shape)}; "
            f"expected ({len(texts)}, {settings.embedding_dimensions}).",
            status_code=500,
        )
    return vectors


def encode_query(text: str, settings: Settings) -> np.ndarray:
    return encode_texts([text], settings)[0]


def _encode_chunks(chunks: list[ChunkRecord], settings: Settings) -> np.ndarray:
    return encode_texts([chunk.text for chunk in chunks], settings)


def _index_in_chroma(document_id: str, settings: Settings, *, force: bool) -> None:
    from app.services.vectordb import VectorDBError, index_document_embeddings

    try:
        index_document_embeddings(document_id, settings, force=force)
    except VectorDBError:
        # NumPy persistence remains the source of truth if indexing fails.
        pass


def _persist(
    settings: Settings,
    document_id: str,
    vectors: np.ndarray,
    index_payload: dict[str, Any],
) -> None:
    storage.ensure_directories(settings)
    np.save(embedding_vector_path(settings, document_id), np.asarray(vectors, dtype=np.float32))
    embedding_index_path(settings, document_id).write_text(
        json.dumps(index_payload, indent=2),
        encoding="utf-8",
    )


def _status(chunk: ChunkRecord, status: str) -> EmbeddingChunkStatus:
    return EmbeddingChunkStatus(
        chunk_id=chunk.id,
        document_id=chunk.document_id,
        filename=chunk.filename,
        file_type=chunk.file_type,
        chunk_index=chunk.chunk_index,
        total_chunks=chunk.total_chunks,
        status=status,
    )
