from pydantic import BaseModel, Field


class ChunkRecord(BaseModel):
    id: str
    document_id: str
    filename: str
    file_type: str
    chunk_index: int
    total_chunks: int
    text: str


class DocumentRecord(BaseModel):
    id: str
    filename: str
    file_type: str
    original_path: str
    chunk_count: int


class DocumentUploadResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    chunk_count: int
    chunks: list[ChunkRecord]


class DocumentListResponse(BaseModel):
    documents: list[DocumentRecord] = Field(default_factory=list)
