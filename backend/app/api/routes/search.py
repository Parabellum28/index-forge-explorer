from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.schemas.search import (
    HybridSearchMatch,
    HybridSearchRequest,
    HybridSearchResponse,
    InspectMatch,
    InspectSearchRequest,
    InspectSearchResponse,
    KeywordSearchMatch,
    KeywordSearchRequest,
    KeywordSearchResponse,
    SemanticSearchMatch,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from app.services.bm25 import BM25Error, search_keywords
from app.services.hybrid import hybrid_search
from app.services.inspection import inspect_search
from app.services.reranking import rerank_candidates
from app.services.embeddings import EmbeddingError, encode_query
from app.services.vectordb import VectorDBError, query_similar_chunks, sync_existing_embeddings

router = APIRouter(prefix="/api/v1/search", tags=["search"])


@router.post(
    "/semantic",
    response_model=SemanticSearchResponse,
    summary="Semantic search over indexed chunk embeddings",
)
def semantic_search(
    payload: SemanticSearchRequest,
    settings: Settings = Depends(get_settings),
) -> SemanticSearchResponse:
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query text is required.")
    try:
        sync_existing_embeddings(settings)
        vector = encode_query(query, settings)
        matches = query_similar_chunks(
            vector,
            settings,
            top_k=payload.top_k,
            document_id=payload.document_id,
        )
    except EmbeddingError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except VectorDBError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return SemanticSearchResponse(
        query=query,
        top_k=payload.top_k,
        model=settings.embedding_model,
        collection=settings.chroma_collection_name,
        results=[SemanticSearchMatch.model_validate(item) for item in matches],
    )


@router.post(
    "/keyword",
    response_model=KeywordSearchResponse,
    summary="BM25 keyword search over ingested chunks",
)
def keyword_search(
    payload: KeywordSearchRequest,
    settings: Settings = Depends(get_settings),
) -> KeywordSearchResponse:
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query text is required.")
    try:
        matches = search_keywords(
            query,
            settings,
            top_k=payload.top_k,
            document_id=payload.document_id,
        )
    except BM25Error as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return KeywordSearchResponse(
        query=query,
        top_k=payload.top_k,
        results=[KeywordSearchMatch.model_validate(item) for item in matches],
    )


@router.post(
    "/hybrid",
    response_model=HybridSearchResponse,
    summary="Hybrid search fusing semantic and BM25 retrieval via RRF",
)
def hybrid_search_endpoint(
    payload: HybridSearchRequest,
    settings: Settings = Depends(get_settings),
) -> HybridSearchResponse:
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query text is required.")

    # When reranking, fetch a wider candidate pool so the cross-encoder can
    # reorder beyond the requested top_k, then truncate after reranking.
    candidate_top_k = payload.top_k
    if payload.rerank:
        candidate_top_k = max(payload.top_k, settings.rerank_candidate_limit)

    matches = hybrid_search(
        query,
        settings,
        top_k=candidate_top_k,
        document_id=payload.document_id,
    )

    rerank_applied = False
    rerank_fallback = False
    if payload.rerank:
        matches, rerank_applied, rerank_fallback = rerank_candidates(
            query, matches, settings
        )
        matches = matches[: payload.top_k]

    return HybridSearchResponse(
        query=query,
        top_k=payload.top_k,
        rrf_k=settings.rrf_k,
        rerank_applied=rerank_applied,
        rerank_fallback=rerank_fallback,
        results=[HybridSearchMatch.model_validate(item) for item in matches],
    )


@router.post(
    "/inspect",
    response_model=InspectSearchResponse,
    summary="Inspect every retrieval stage for a query",
)
def inspect_search_endpoint(
    payload: InspectSearchRequest,
    settings: Settings = Depends(get_settings),
) -> InspectSearchResponse:
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query text is required.")

    report = inspect_search(
        query,
        settings,
        top_k=payload.top_k,
        document_id=payload.document_id,
        rerank=payload.rerank,
    )
    return InspectSearchResponse(
        query=report["query"],
        top_k=report["top_k"],
        rerank=report["rerank"],
        rerank_applied=report["rerank_applied"],
        rerank_fallback=report["rerank_fallback"],
        semantic=[InspectMatch.model_validate(item) for item in report["semantic"]],
        keyword=[InspectMatch.model_validate(item) for item in report["keyword"]],
        hybrid=[InspectMatch.model_validate(item) for item in report["hybrid"]],
        final=[InspectMatch.model_validate(item) for item in report["final"]],
    )
