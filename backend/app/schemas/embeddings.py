from pydantic import BaseModel, Field


class EmbeddingChunkStatus(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    file_type: str
    chunk_index: int
    total_chunks: int
    status: str


class EmbeddingResponse(BaseModel):
    document_id: str
    model: str
    dimensions: int
    embedded_count: int
    skipped_count: int
    chunks: list[EmbeddingChunkStatus] = Field(default_factory=list)
