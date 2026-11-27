from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.embeddings import (
    EmbeddingError,
    embed_document,
    get_embedding_model,
    load_stored_embeddings,
    reset_embedding_model,
)
from app.services.storage import load_chunk_records

UPLOAD_URL = "/api/v1/documents/upload"
EMBED_URL = "/api/v1/documents/{document_id}/embeddings"


def _upload(client: TestClient, name: str = "notes.txt", body: bytes = b"IndexForge embedding test") -> str:
    response = client.post(UPLOAD_URL, files={"file": (name, body, "text/plain")})
    assert response.status_code == 201
    return response.json()["id"]


def test_generated_vectors_are_384_dimensional(client: TestClient) -> None:
    document_id = _upload(client)
    settings = get_settings()
    vectors, index = load_stored_embeddings(settings, document_id)

    assert vectors.dtype == np.float32
    assert vectors.shape == (1, 384)
    assert index[0]["chunk_id"] == load_chunk_records(settings, document_id)[0].id
    assert index[0]["document_id"] == document_id
    assert "vector" not in index[0]


def test_embeddings_are_persisted_as_numpy_not_strings(client: TestClient, data_dir: Path) -> None:
    document_id = _upload(client)
    vector_path = data_dir / "embeddings" / f"{document_id}.npy"
    index_path = data_dir / "embeddings" / f"{document_id}.json"

    assert vector_path.exists()
    assert index_path.exists()
    loaded = np.load(vector_path)
    assert isinstance(loaded, np.ndarray)
    assert loaded.dtype != object
    assert not any(isinstance(value, str) for value in loaded.flatten())


def test_skips_already_processed_chunks_unless_forced(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    encode_calls: list[int] = []

    class CountingModel:
        def encode(self, sentences: list[str], convert_to_numpy: bool = True, **kwargs: object) -> np.ndarray:
            encode_calls.append(len(sentences))
            return np.ones((len(sentences), 384), dtype=np.float32)

    monkeypatch.setattr(
        "app.services.embeddings.get_embedding_model",
        lambda settings: CountingModel(),
    )

    document_id = _upload(client)
    assert encode_calls == [1]

    skipped = client.post(EMBED_URL.format(document_id=document_id))
    assert skipped.status_code == 200
    payload = skipped.json()
    assert payload["model"] == "all-MiniLM-L6-v2"
    assert payload["dimensions"] == 384
    assert payload["embedded_count"] == 0
    assert payload["skipped_count"] == 1
    assert encode_calls == [1]

    forced = client.post(EMBED_URL.format(document_id=document_id), params={"force": True})
    assert forced.status_code == 200
    assert forced.json()["embedded_count"] == 1
    assert forced.json()["skipped_count"] == 0
    assert encode_calls == [1, 1]


def test_embedding_missing_document_returns_404(client: TestClient) -> None:
    response = client.post(EMBED_URL.format(document_id="00000000-0000-0000-0000-000000000000"))
    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found."


def test_wrong_vector_dimensions_are_rejected(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    document_id = _upload(client)

    class BadModel:
        def encode(self, sentences: list[str], convert_to_numpy: bool = True, **kwargs: object) -> np.ndarray:
            return np.ones((len(sentences), 8), dtype=np.float32)

    monkeypatch.setattr(
        "app.services.embeddings.get_embedding_model",
        lambda settings: BadModel(),
    )

    response = client.post(EMBED_URL.format(document_id=document_id), params={"force": True})
    assert response.status_code == 500
    assert "expected (1, 384)" in response.json()["detail"]


def test_embed_document_raises_when_chunks_missing(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = get_settings()
    document_id = "missing-chunks"
    (data_dir / "documents").mkdir(parents=True)
    (data_dir / "documents" / f"{document_id}.json").write_text(
        '{"id":"%s","filename":"x.txt","file_type":"txt","original_path":"x","chunk_count":1}'
        % document_id,
        encoding="utf-8",
    )
    with pytest.raises(EmbeddingError, match="No chunks found"):
        embed_document(document_id, settings)


def test_sentence_transformer_is_loaded_once(monkeypatch: pytest.MonkeyPatch) -> None:
    created: list[str] = []

    def fake_create(model_name: str) -> object:
        created.append(model_name)
        return object()

    reset_embedding_model()
    monkeypatch.setattr(
        "app.services.embeddings._create_sentence_transformer",
        fake_create,
    )
    # Bypass the autouse mock so the cached loader is exercised.
    monkeypatch.setattr(
        "app.services.embeddings.get_embedding_model",
        lambda settings: get_embedding_model.__wrapped__(settings)
        if hasattr(get_embedding_model, "__wrapped__")
        else __import__("app.services.embeddings", fromlist=["_load_sentence_transformer"])._load_sentence_transformer(
            settings.embedding_model
        ),
    )
