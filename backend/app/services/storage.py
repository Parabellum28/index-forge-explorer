import json
import shutil
from pathlib import Path

from app.core.config import Settings
from app.schemas.documents import ChunkRecord, DocumentRecord


def data_root(settings: Settings) -> Path:
    path = Path(settings.data_dir)
    if not path.is_absolute():
        path = Path.cwd() / path
    return path


def originals_dir(settings: Settings) -> Path:
    return data_root(settings) / "originals"


def documents_dir(settings: Settings) -> Path:
    return data_root(settings) / "documents"


def chunks_dir(settings: Settings) -> Path:
    return data_root(settings) / "chunks"


def embeddings_dir(settings: Settings) -> Path:
    return data_root(settings) / "embeddings"


def ensure_directories(settings: Settings) -> None:
    originals_dir(settings).mkdir(parents=True, exist_ok=True)
    documents_dir(settings).mkdir(parents=True, exist_ok=True)
    chunks_dir(settings).mkdir(parents=True, exist_ok=True)
    embeddings_dir(settings).mkdir(parents=True, exist_ok=True)


def save_original(settings: Settings, document_id: str, filename: str, content: bytes) -> Path:
    ensure_directories(settings)
    target_dir = originals_dir(settings) / document_id
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / filename
    path.write_bytes(content)
    return path


def save_document_record(settings: Settings, record: DocumentRecord) -> None:
    ensure_directories(settings)
    path = documents_dir(settings) / f"{record.id}.json"
    path.write_text(record.model_dump_json(indent=2), encoding="utf-8")


def save_chunk_records(settings: Settings, document_id: str, chunks: list[ChunkRecord]) -> None:
    ensure_directories(settings)
    path = chunks_dir(settings) / f"{document_id}.json"
    payload = [chunk.model_dump() for chunk in chunks]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_document_record(settings: Settings, document_id: str) -> DocumentRecord | None:
    path = documents_dir(settings) / f"{document_id}.json"
    if not path.exists():
        return None
    return DocumentRecord.model_validate_json(path.read_text(encoding="utf-8"))


def load_chunk_records(settings: Settings, document_id: str) -> list[ChunkRecord] | None:
    path = chunks_dir(settings) / f"{document_id}.json"
    if not path.exists():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [ChunkRecord.model_validate(item) for item in payload]

def delete_document_files(settings: Settings, document_id: str) -> None:
    """Remove all persisted files for a document. Missing files are ignored."""
    originals = originals_dir(settings) / document_id
    if originals.exists():
        shutil.rmtree(originals, ignore_errors=True)
    for path in (
        documents_dir(settings) / f"{document_id}.json",
        chunks_dir(settings) / f"{document_id}.json",
        embeddings_dir(settings) / f"{document_id}.npy",
        embeddings_dir(settings) / f"{document_id}.json",
    ):
        path.unlink(missing_ok=True)


def list_document_records(settings: Settings) -> list[DocumentRecord]:
    directory = documents_dir(settings)
    if not directory.exists():
        return []
    records: list[DocumentRecord] = []
    for path in sorted(directory.glob("*.json")):
        records.append(DocumentRecord.model_validate_json(path.read_text(encoding="utf-8")))
    return records
