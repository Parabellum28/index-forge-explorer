from pydantic import BaseModel, Field


class EvaluationQueryLabel(BaseModel):
    query: str = Field(min_length=1)
    relevant_chunk_ids: list[str] = Field(default_factory=list)


class EvaluationDatasetCreate(BaseModel):
    name: str = Field(min_length=1)
    queries: list[EvaluationQueryLabel] = Field(min_length=1)


class EvaluationDatasetSummary(BaseModel):
    id: str
    name: str
    query_count: int
    created_at: str | None = None


class EvaluationDatasetDetail(BaseModel):
    id: str
    name: str
    queries: list[EvaluationQueryLabel]
    created_at: str | None = None
    updated_at: str | None = None


class EvaluationDatasetUpdate(BaseModel):
    name: str | None = None
    queries: list[EvaluationQueryLabel] = Field(min_length=1)


class EvaluationQueryAppend(BaseModel):
    query: str = Field(min_length=1)
    relevant_chunk_ids: list[str] = Field(default_factory=list)


class IndexedChunk(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    file_type: str
    chunk_index: int
    total_chunks: int
    text: str


class EvaluationRunRequest(BaseModel):
    dataset_id: str = Field(min_length=1)
    k: int = Field(default=5, ge=1, le=50)


class StrategyMetrics(BaseModel):
    precision_at_k: float
    recall_at_k: float
    mrr: float


class StrategyQueryResult(BaseModel):
    retrieved_chunk_ids: list[str]
    precision_at_k: float
    recall_at_k: float
    mrr: float


class EvaluationQueryResult(BaseModel):
    query: str
    relevant_chunk_ids: list[str]
    missing_chunk_ids: list[str] = Field(default_factory=list)
    strategies: dict[str, StrategyQueryResult]


class EvaluationRunResponse(BaseModel):
    id: str
    dataset_id: str
    dataset_name: str
    k: int
    query_count: int
    strategies: list[str]
    per_query: list[EvaluationQueryResult]
    aggregate: dict[str, StrategyMetrics]
    warnings: list[str] = Field(default_factory=list)
    created_at: str
