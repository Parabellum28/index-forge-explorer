"""Cross-encoder reranking for hybrid retrieval candidates.

Scores (query, chunk_text) pairs with a Sentence Transformers CrossEncoder
(default cross-encoder/ms-marco-MiniLM-L-6-v2) and reorders candidates by
descending relevance. The model is loaded once and cached per model name.
On any model failure the original hybrid ranking is returned unchanged with
a fallback indicator.
"""

from __future__ import annotations

from typing import Any

from app.core.config import Settings

_model_cache: dict[str, Any] = {}


def _create_cross_encoder(model_name: str) -> Any:
    from sentence_transformers import CrossEncoder

    return CrossEncoder(model_name)


def get_cross_encoder(settings: Settings) -> Any:
    """Load the CrossEncoder once per model name and reuse it."""
    model_name = settings.rerank_model
    model = _model_cache.get(model_name)
    if model is None:
        model = _create_cross_encoder(model_name)
        _model_cache[model_name] = model
    return model


def reset_rerank_model() -> None:
    _model_cache.clear()


def rerank_candidates(
    query: str,
    candidates: list[dict[str, Any]],
    settings: Settings,
) -> tuple[list[dict[str, Any]], bool, bool]:
    """Rerank hybrid candidates with the cross-encoder.

    Returns (ranked_candidates, applied, fallback).
    - applied: True when cross-encoder scores were produced.
    - fallback: True when scoring failed and the input order is preserved.

    Only the first ``settings.rerank_candidate_limit`` candidates are scored;
    any remainder keeps its original position after the reranked head.
    Each scored candidate gains ``rerank_score`` and ``original_rrf_score``.
    """
    if not candidates:
        return candidates, False, False

    limit = max(1, settings.rerank_candidate_limit)
    head = list(candidates[:limit])
    tail = list(candidates[limit:])

    try:
        model = get_cross_encoder(settings)
        pairs = [(query, candidate["text"]) for candidate in head]
        raw_scores = model.predict(pairs, show_progress_bar=False)
    except Exception:
        return list(candidates), False, True

    scored = [
        (float(score), index, candidate)
        for index, (score, candidate) in enumerate(zip(raw_scores, head, strict=True))
    ]
    # Stable deterministic order: score desc, then original hybrid position.
    scored.sort(key=lambda item: (-item[0], item[1]))

    ranked: list[dict[str, Any]] = []
    for score, _index, candidate in scored:
        enriched = dict(candidate)
        enriched["original_rrf_score"] = enriched.get("rrf_score")
        enriched["rerank_score"] = score
        ranked.append(enriched)
    ranked.extend(tail)
    return ranked, True, False
