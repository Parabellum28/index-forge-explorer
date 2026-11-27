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
