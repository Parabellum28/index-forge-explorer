from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.schemas.search import (
    KeywordSearchMatch,
    KeywordSearchRequest,
    KeywordSearchResponse,
    SemanticSearchMatch,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from app.services.bm25 import BM25Error, search_keywords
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
