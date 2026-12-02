from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.config import Settings, get_settings
from app.schemas.documents import DocumentListResponse, DocumentUploadResponse
from app.services.ingestion import IngestionError, delete_document, ingest_document
from app.services.storage import list_document_records

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


async def _read_limited(upload: UploadFile, max_bytes: int) -> bytes:
    buffer = bytearray()
    while True:
        chunk = await upload.read(1024 * 1024)
        if not chunk:
            break
        buffer.extend(chunk)
        if len(buffer) > max_bytes:
            raise IngestionError("File exceeds the 10 MB upload limit.", status_code=413)
    return bytes(buffer)


@router.post("/upload", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
) -> DocumentUploadResponse:
    try:
        content = await _read_limited(file, settings.max_upload_bytes)
        return ingest_document(file.filename or "", content, settings)
    except IngestionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("", response_model=DocumentListResponse)
def list_documents(settings: Settings = Depends(get_settings)) -> DocumentListResponse:
    return DocumentListResponse(documents=list_document_records(settings))


@router.delete("/{document_id}", status_code=204)
def remove_document(document_id: str, settings: Settings = Depends(get_settings)) -> None:
    try:
        delete_document(document_id, settings)
    except IngestionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
