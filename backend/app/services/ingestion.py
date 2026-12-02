from pathlib import Path
from uuid import uuid4

from app.core.config import Settings
from app.schemas.documents import ChunkRecord, DocumentRecord, DocumentUploadResponse
from app.services.chunking import chunk_text
from app.services.bm25 import BM25Error, rebuild_bm25_index
from app.services.embeddings import EmbeddingError, embed_document
from app.services.extraction import ExtractionError, extract_text
from app.services.vectordb import VectorDBError, delete_document_embeddings
from app.services import storage

ALLOWED_EXTENSIONS = {".pdf": "pdf", ".docx": "docx", ".txt": "txt"}


class IngestionError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def file_type_for_name(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    file_type = ALLOWED_EXTENSIONS.get(suffix)
    if file_type is None:
        raise IngestionError(
            "Unsupported file type. Upload a PDF, DOCX, or TXT file.",
            status_code=400,
        )
    return file_type


def safe_filename(filename: str) -> str:
    name = Path(filename).name.strip()
    if not name or name in {".", ".."}:
        raise IngestionError("A valid filename is required.", status_code=400)
    return name


def ingest_document(filename: str, content: bytes, settings: Settings) -> DocumentUploadResponse:
    stored_name = safe_filename(filename)
    file_type = file_type_for_name(stored_name)

    if not content:
        raise IngestionError("Empty files cannot be ingested.", status_code=400)
    if len(content) > settings.max_upload_bytes:
        raise IngestionError("File exceeds the 10 MB upload limit.", status_code=413)

    try:
        text = extract_text(content, file_type)
    except ExtractionError as exc:
        raise IngestionError(str(exc), status_code=400) from exc

    if not text:
        raise IngestionError(
            "No extractable text found. Image-only or scanned PDFs are not OCR-processed.",
            status_code=400,
        )

    pieces = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    document_id = str(uuid4())
    total_chunks = len(pieces)
    chunks = [
        ChunkRecord(
            id=str(uuid4()),
            document_id=document_id,
            filename=stored_name,
            file_type=file_type,
            chunk_index=index,
            total_chunks=total_chunks,
            text=piece,
        )
        for index, piece in enumerate(pieces)
    ]

    original_path = storage.save_original(settings, document_id, stored_name, content)
    record = DocumentRecord(
        id=document_id,
        filename=stored_name,
        file_type=file_type,
        original_path=str(original_path),
        chunk_count=total_chunks,
    )
    storage.save_document_record(settings, record)
    storage.save_chunk_records(settings, document_id, chunks)
    try:
        rebuild_bm25_index(settings)
    except BM25Error:
        pass
    try:
        embed_document(document_id, settings, force=False)
    except (EmbeddingError, VectorDBError):
        # Chunks remain available for a later POST .../embeddings call.
        pass

    return DocumentUploadResponse(
        id=document_id,
        filename=stored_name,
        file_type=file_type,
        chunk_count=total_chunks,
        chunks=chunks,
    )


def delete_document(document_id: str, settings: Settings) -> None:
    """Delete a document and all derived index data. Missing documents raise 404."""
    if storage.load_document_record(settings, document_id) is None:
        raise IngestionError("Document not found.", status_code=404)

    try:
        delete_document_embeddings(document_id, settings)
    except VectorDBError:
        # Persisted files are the source of truth; Chroma cleanup is retried on next sync.
        pass

    storage.delete_document_files(settings, document_id)

    try:
        rebuild_bm25_index(settings)
    except BM25Error:
        pass
