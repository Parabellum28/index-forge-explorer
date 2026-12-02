from typing import Any, Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    query: str = Field(min_length=1)
    strategy: Literal["semantic", "keyword", "hybrid"] = "hybrid"
    top_k: int = Field(default=5, ge=1, le=50)
    document_id: str | None = None
    rerank: bool = True


class AskSource(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    chunk_index: int
    score: float | None = None


class AskResponse(BaseModel):
    query: str
    strategy: str
    top_k: int
    rerank: bool
    rerank_applied: bool = False
    rerank_fallback: bool = False
    answer: str
    sources: list[AskSource] = Field(default_factory=list)
    context_chunks: int = 0
    llm_model: str | None = None
    llm_used: bool = False
    generated_at: str


class PdfReportRequest(BaseModel):
    """Payload mirroring AskResponse for standalone PDF rendering."""

    query: str = Field(min_length=1)
    answer: str
    sources: list[AskSource] = Field(default_factory=list)
    strategy: str = "hybrid"
    top_k: int = 5
    rerank: bool = True
    rerank_applied: bool = False
    context_chunks: int = 0
    llm_model: str | None = None
    generated_at: str | None = None
    extra: dict[str, Any] | None = None
