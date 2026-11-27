"""Retrieval inspection: expose every stage of the retrieval pipeline.

Composes the existing semantic, BM25, RRF and cross-encoder services without
duplicating their algorithms, and returns each leg's ranked results with the
scores that leg actually produced.
"""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.services.bm25 import BM25Error, search_keywords
from app.services.hybrid import _candidate_count, fuse_results, semantic_matches
from app.services.reranking import rerank_candidates


def _base(item: dict[str, Any], rank: int) -> dict[str, Any]:
    return {
        "rank": rank,
        "chunk_id": item["chunk_id"],
        "document_id": item["document_id"],
        "filename": item["filename"],
        "chunk_index": item["chunk_index"],
        "text": item["text"],
    }


def _keyword_leg(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {**_base(match, rank), "score": match["score"]}
        for rank, match in enumerate(matches, start=1)
    ]


def _semantic_leg(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            **_base(match, rank),
            "similarity": match.get("similarity"),
            "distance": match.get("distance"),
        }
        for rank, match in enumerate(matches, start=1)
    ]


def _hybrid_leg(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            **_base(match, rank),
            "rrf_score": match["rrf_score"],
            "semantic_rank": match.get("semantic_rank"),
            "keyword_rank": match.get("keyword_rank"),
        }
        for rank, match in enumerate(matches, start=1)
    ]


def _final_leg(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            **_base(match, rank),
            "rrf_score": match.get("rrf_score"),
            "semantic_rank": match.get("semantic_rank"),
            "keyword_rank": match.get("keyword_rank"),
            "rerank_score": match.get("rerank_score"),
            "original_rrf_score": match.get("original_rrf_score"),
        }
        for rank, match in enumerate(matches, start=1)
    ]


def inspect_search(
    query: str,
    settings: Settings,
    *,
    top_k: int = 5,
    document_id: str | None = None,
    rerank: bool = True,
) -> dict[str, Any]:
    """Run the full retrieval pipeline and expose each stage's output."""
    query = query.strip()
    candidates = _candidate_count(top_k)

    semantic = semantic_matches(
        query, settings, top_k=candidates, document_id=document_id
    )
    try:
        keyword = search_keywords(
            query, settings, top_k=candidates, document_id=document_id
        )
    except BM25Error:
        keyword = []

    fused = fuse_results(semantic, keyword, k=settings.rrf_k)
    hybrid_ranked = fused[:top_k]

    final = hybrid_ranked
    rerank_applied = False
    rerank_fallback = False
    if rerank:
        pool_size = max(top_k, settings.rerank_candidate_limit)
        pool = fused[:pool_size]
        final, rerank_applied, rerank_fallback = rerank_candidates(
            query, pool, settings
        )
        final = final[:top_k]

    return {
        "query": query,
        "top_k": top_k,
        "rerank": rerank,
        "rerank_applied": rerank_applied,
        "rerank_fallback": rerank_fallback,
        "semantic": _semantic_leg(semantic[:top_k]),
        "keyword": _keyword_leg(keyword[:top_k]),
        "hybrid": _hybrid_leg(hybrid_ranked),
        "final": _final_leg(final),
    }
