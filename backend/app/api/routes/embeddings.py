from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import Settings, get_settings
from app.schemas.embeddings import EmbeddingResponse
from app.services.embeddings import EmbeddingError, embed_document
from app.services.vectordb import VectorDBError

router = APIRouter(prefix="/api/v1/documents", tags=["embeddings"])


@router.post(
    "/{document_id}/embeddings",
    response_model=EmbeddingResponse,
    summary="Generate embeddings for an ingested document",
    description=(
        "Encodes stored chunks with Sentence Transformers "
        "(default all-MiniLM-L6-v2, 384 dimensions). "
        "Already-embedded chunks are skipped unless force=true."
    ),
)
def generate_document_embeddings(
    document_id: str,
    force: bool = Query(default=False),
    settings: Settings = Depends(get_settings),
) -> EmbeddingResponse:
    try:
        return embed_document(document_id, settings, force=force)
    except EmbeddingError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except VectorDBError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
