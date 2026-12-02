"""Ask IndexForge orchestration: retrieval -> optional rerank -> LLM answer."""

from __future__ import annotations

import logging
from typing import Any, Literal

from app.core.config import Settings
from app.services.bm25 import BM25Error, search_keywords
from app.services.hybrid import hybrid_search, semantic_matches
from app.services.llm import LLMError, generate_answer
from app.services.reranking import rerank_candidates

logger = logging.getLogger("indexforge.answer")

Strategy = Literal["semantic", "keyword", "hybrid"]

EMPTY_ANSWER = (
    "The answer cannot be found in the uploaded documents. "
    "No relevant context was retrieved for this question."
)


def retrieve_context(
    query: str,
    settings: Settings,
    *,
    strategy: Strategy,
    top_k: int,
    document_id: str | None,
    rerank: bool,
) -> tuple[list[dict[str, Any]], bool, bool]:
    """Run the selected retrieval strategy and optional reranking.

    Returns (matches, rerank_applied, rerank_fallback).
    """
    candidate_top_k = top_k
    if rerank:
        candidate_top_k = max(top_k, settings.rerank_candidate_limit)

    if strategy == "semantic":
        matches = semantic_matches(
            query, settings, top_k=candidate_top_k, document_id=document_id
        )
    elif strategy == "keyword":
        try:
            matches = search_keywords(
                query, settings, top_k=candidate_top_k, document_id=document_id
            )
        except BM25Error as exc:
            logger.warning("ask.retrieve bm25 failed: %s", exc.message)
            matches = []
    else:
        matches = hybrid_search(
            query, settings, top_k=candidate_top_k, document_id=document_id
        )

    logger.info(
        "ask.retrieve strategy=%s candidates=%d rerank=%s",
        strategy,
        len(matches),
        rerank,
    )

    rerank_applied = False
    rerank_fallback = False
    if rerank and matches:
        matches, rerank_applied, rerank_fallback = rerank_candidates(
            query, matches, settings
        )
        logger.info(
            "ask.rerank applied=%s fallback=%s", rerank_applied, rerank_fallback
        )

    return matches[:top_k], rerank_applied, rerank_fallback


def ask_question(
    query: str,
    settings: Settings,
    *,
    strategy: Strategy = "hybrid",
    top_k: int = 5,
    document_id: str | None = None,
    rerank: bool = True,
) -> dict[str, Any]:
    """Full pipeline: retrieve, rerank, generate a grounded answer."""
    query = query.strip()
    matches, rerank_applied, rerank_fallback = retrieve_context(
        query,
        settings,
        strategy=strategy,
        top_k=top_k,
        document_id=document_id,
        rerank=rerank,
    )

    if not matches:
        logger.info("ask.empty query=%r strategy=%s", query, strategy)
        return {
            "query": query,
            "strategy": strategy,
            "top_k": top_k,
            "rerank": rerank,
            "rerank_applied": rerank_applied,
            "rerank_fallback": rerank_fallback,
            "answer": EMPTY_ANSWER,
            "sources": [],
            "context_chunks": 0,
            "llm_model": None,
            "llm_used": False,
        }

    try:
        answer = generate_answer(query, matches, settings)
    except LLMError:
        raise

    sources = [
        {
            "chunk_id": m["chunk_id"],
            "document_id": m["document_id"],
            "filename": m["filename"],
            "chunk_index": m["chunk_index"],
            "score": m.get("rerank_score", m.get("rrf_score", m.get("score", m.get("similarity")))),
        }
        for m in matches
    ]

    return {
        "query": query,
        "strategy": strategy,
        "top_k": top_k,
        "rerank": rerank,
        "rerank_applied": rerank_applied,
        "rerank_fallback": rerank_fallback,
        "answer": answer,
        "sources": sources,
        "context_chunks": len(matches),
        "llm_model": settings.llm_model,
        "llm_used": True,
    }
