from pydantic import BaseModel, Field


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=50)
    document_id: str | None = None


class SemanticSearchMatch(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    chunk_index: int
    text: str
    distance: float
    similarity: float


class SemanticSearchResponse(BaseModel):
    query: str
    top_k: int
    model: str
    collection: str
    results: list[SemanticSearchMatch] = Field(default_factory=list)


class KeywordSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=50)
    document_id: str | None = None


class KeywordSearchMatch(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    chunk_index: int
    text: str
    score: float


class KeywordSearchResponse(BaseModel):
    query: str
    top_k: int
    results: list[KeywordSearchMatch] = Field(default_factory=list)


class HybridSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=50)
    document_id: str | None = None
    rerank: bool = False


class HybridSearchMatch(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    chunk_index: int
    text: str
    semantic_rank: int | None = None
    keyword_rank: int | None = None
    rrf_score: float
    rerank_score: float | None = None
    original_rrf_score: float | None = None


class HybridSearchResponse(BaseModel):
    query: str
    top_k: int
    rrf_k: int
    rerank_applied: bool = False
    rerank_fallback: bool = False
    results: list[HybridSearchMatch] = Field(default_factory=list)


class InspectSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=50)
    document_id: str | None = None
    rerank: bool = True


class InspectMatch(BaseModel):
    rank: int
    chunk_id: str
    document_id: str
    filename: str
    chunk_index: int
    text: str
    similarity: float | None = None
    distance: float | None = None
    score: float | None = None
    rrf_score: float | None = None
    semantic_rank: int | None = None
    keyword_rank: int | None = None
    rerank_score: float | None = None
    original_rrf_score: float | None = None


class InspectSearchResponse(BaseModel):
    query: str
    top_k: int
    rerank: bool
    rerank_applied: bool = False
    rerank_fallback: bool = False
    semantic: list[InspectMatch] = Field(default_factory=list)
    keyword: list[InspectMatch] = Field(default_factory=list)
    hybrid: list[InspectMatch] = Field(default_factory=list)
    final: list[InspectMatch] = Field(default_factory=list)
