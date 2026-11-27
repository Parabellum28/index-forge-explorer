"""Hybrid retrieval combining semantic and BM25 keyword search via RRF.

Reciprocal Rank Fusion: score(d) = sum over retrieval lists of 1 / (k + rank(d)).
Only ranks are fused — raw BM25 and cosine scores are never mixed.
"""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.services.bm25 import search_keywords
from app.services.embeddings import EmbeddingError, encode_query
from app.services.vectordb import VectorDBError, query_similar_chunks, sync_existing_embeddings

# Candidate pool fetched from each retriever so fused top_k is not starved.
_CANDIDATE_POOL = 20
_MAX_CANDIDATES = 50


def _candidate_count(top_k: int) -> int:
    return min(_MAX_CANDIDATES, max(top_k, _CANDIDATE_POOL))


def _base_record(match: dict[str, Any]) -> dict[str, Any]:
    return {
        "chunk_id": match["chunk_id"],
        "document_id": match["document_id"],
        "filename": match["filename"],
        "chunk_index": match["chunk_index"],
        "text": match["text"],
    }


def fuse_results(
    semantic_matches: list[dict[str, Any]],
    keyword_matches: list[dict[str, Any]],
    *,
    k: int = 60,
) -> list[dict[str, Any]]:
    """Fuse ranked retrieval lists with Reciprocal Rank Fusion.

    Returns deduplicated results (keyed by chunk_id) sorted by descending
    RRF score. Ties break deterministically on best rank, then chunk_id.
    """
    fused: dict[str, dict[str, Any]] = {}

    for rank, match in enumerate(semantic_matches, start=1):
        chunk_id = match["chunk_id"]
        entry = fused.get(chunk_id)
        if entry is None:
            entry = _base_record(match)
            entry["semantic_rank"] = None
            entry["keyword_rank"] = None
            entry["rrf_score"] = 0.0
            entry["_best_rank"] = rank
            fused[chunk_id] = entry
        entry["semantic_rank"] = rank
        entry["rrf_score"] += 1.0 / (k + rank)
        entry["_best_rank"] = min(entry["_best_rank"], rank)

    for rank, match in enumerate(keyword_matches, start=1):
        chunk_id = match["chunk_id"]
        entry = fused.get(chunk_id)
        if entry is None:
            entry = _base_record(match)
            entry["semantic_rank"] = None
            entry["keyword_rank"] = None
            entry["rrf_score"] = 0.0
            entry["_best_rank"] = rank
            fused[chunk_id] = entry
        entry["keyword_rank"] = rank
        entry["rrf_score"] += 1.0 / (k + rank)
        entry["_best_rank"] = min(entry["_best_rank"], rank)

    ordered = sorted(
        fused.values(),
        key=lambda item: (-item["rrf_score"], item["_best_rank"], item["chunk_id"]),
    )
    for item in ordered:
        del item["_best_rank"]
    return ordered


def semantic_matches(
    query: str,
    settings: Settings,
    *,
    top_k: int,
    document_id: str | None,
) -> list[dict[str, Any]]:
    """Run semantic retrieval; degrade to an empty list if unavailable."""
    try:
        sync_existing_embeddings(settings)
        vector = encode_query(query, settings)
        return query_similar_chunks(
            vector,
            settings,
            top_k=top_k,
            document_id=document_id,
        )
    except (EmbeddingError, VectorDBError):
        return []


def hybrid_search(
    query: str,
    settings: Settings,
    *,
    top_k: int = 5,
    document_id: str | None = None,
) -> list[dict[str, Any]]:
    """Execute semantic + BM25 retrieval and fuse with RRF."""
    query = query.strip()
    if not query:
        return []

    candidates = _candidate_count(top_k)
    semantic = semantic_matches(
        query, settings, top_k=candidates, document_id=document_id
    )
    keyword = search_keywords(
        query, settings, top_k=candidates, document_id=document_id
    )

    fused = fuse_results(semantic, keyword, k=settings.rrf_k)
    return fused[:top_k]
