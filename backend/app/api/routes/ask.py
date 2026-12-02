import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.core.config import Settings, get_settings
from app.schemas.answer import AskRequest, AskResponse, AskSource, PdfReportRequest
from app.services.answer import ask_question
from app.services.llm import LLMError
from app.services.pdf_report import build_answer_pdf

logger = logging.getLogger("indexforge.api.ask")

router = APIRouter(prefix="/api/v1/ask", tags=["ask"])


@router.post("", response_model=AskResponse, summary="Generate a grounded answer from retrieved context")
def ask(
    payload: AskRequest,
    settings: Settings = Depends(get_settings),
) -> AskResponse:
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query text is required.")

    started = time.perf_counter()
    logger.info(
        "ask.request query=%r strategy=%s top_k=%d rerank=%s",
        query,
        payload.strategy,
        payload.top_k,
        payload.rerank,
    )
    try:
        result = ask_question(
            query,
            settings,
            strategy=payload.strategy,
            top_k=payload.top_k,
            document_id=payload.document_id,
            rerank=payload.rerank,
        )
    except LLMError as exc:
        logger.error("ask.llm_error status=%d message=%s", exc.status_code, exc.message)
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    elapsed = time.perf_counter() - started
    response = AskResponse(
        query=result["query"],
        strategy=result["strategy"],
        top_k=result["top_k"],
        rerank=result["rerank"],
        rerank_applied=result["rerank_applied"],
        rerank_fallback=result["rerank_fallback"],
        answer=result["answer"],
        sources=[AskSource.model_validate(s) for s in result["sources"]],
        context_chunks=result["context_chunks"],
        llm_model=result["llm_model"],
        llm_used=result["llm_used"],
        generated_at=datetime.now(timezone.utc).isoformat(),
    )
    logger.info(
        "ask.response status=200 elapsed=%.2fs chunks=%d llm_used=%s",
        elapsed,
        response.context_chunks,
        response.llm_used,
    )
    return response


@router.post("/pdf", summary="Render an answer report as a downloadable PDF")
def ask_pdf(
    payload: PdfReportRequest,
    settings: Settings = Depends(get_settings),
) -> Response:
    started = time.perf_counter()
    logger.info("pdf.request query=%r strategy=%s", payload.query, payload.strategy)
    try:
        pdf_bytes = build_answer_pdf(payload.model_dump())
    except Exception as exc:
        logger.error("pdf.error message=%s", exc)
        raise HTTPException(status_code=500, detail="Failed to generate PDF report.") from exc

    elapsed = time.perf_counter() - started
    logger.info("pdf.response status=200 elapsed=%.2fs bytes=%d", elapsed, len(pdf_bytes))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="indexforge-answer.pdf"'
        },
    )
