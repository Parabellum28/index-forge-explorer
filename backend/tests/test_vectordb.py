from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.storage import load_chunk_records
from app.services.vectordb import (
    chroma_path,
    get_collection,
    index_document_embeddings,
    query_similar_chunks,
    reset_chroma_client,
)

UPLOAD_URL = "/api/v1/documents/upload"
SEARCH_URL = "/api/v1/search/semantic"


def _upload(client: TestClient, name: str, body: bytes) -> dict:
    response = client.post(UPLOAD_URL, files={"file": (name, body, "text/plain")})
    assert response.status_code == 201
    return response.json()


def test_vector_insertion_retrieval_and_metadata(client: TestClient) -> None:
    payload = _upload(client, "notes.txt", b"IndexForge chroma insertion test")
    settings = get_settings()
    collection = get_collection(settings)
    chunk_id = payload["chunks"][0]["id"]

    stored = collection.get(ids=[chunk_id], include=["documents", "metadatas", "embeddings"])
    assert stored["ids"] == [chunk_id]
    assert stored["documents"] == ["IndexForge chroma insertion test"]
    metadata = stored["metadatas"][0]
    assert metadata["document_id"] == payload["id"]
    assert metadata["chunk_id"] == chunk_id
    assert metadata["filename"] == "notes.txt"
    assert metadata["chunk_index"] == 0
    embedding = np.asarray(stored["embeddings"][0])
    assert embedding.shape == (384,)


def test_duplicate_prevention(client: TestClient) -> None:
    payload = _upload(client, "notes.txt", b"duplicate check")
    settings = get_settings()
    first = index_document_embeddings(payload["id"], settings, force=False)
    second = index_document_embeddings(payload["id"], settings, force=False)
    assert first == 0
    assert second == 0
    assert get_collection(settings).count() == 1


def test_top_k_limits(client: TestClient) -> None:
    _upload(client, "a.txt", b"alpha document about retrieval")
    _upload(client, "b.txt", b"beta document about retrieval")
    _upload(client, "c.txt", b"gamma document about retrieval")

    limited = client.post(SEARCH_URL, json={"query": "retrieval", "top_k": 2})
    defaulted = client.post(SEARCH_URL, json={"query": "retrieval"})
    assert limited.status_code == 200
    assert defaulted.status_code == 200
    assert len(limited.json()["results"]) == 2
    assert len(defaulted.json()["results"]) == 3
    assert defaulted.json()["top_k"] == 5
    assert defaulted.json()["model"] == "all-MiniLM-L6-v2"
    assert defaulted.json()["collection"] == "indexforge_chunks"


def test_document_id_filtering(client: TestClient) -> None:
    first = _upload(client, "one.txt", b"first unique corpus")
    _upload(client, "two.txt", b"second unique corpus")

    response = client.post(
        SEARCH_URL,
        json={"query": "corpus", "top_k": 5, "document_id": first["id"]},
    )
    assert response.status_code == 200
    results = response.json()["results"]
    assert results
    assert all(item["document_id"] == first["id"] for item in results)
    assert all(item["filename"] == "one.txt" for item in results)


def test_persistent_storage_survives_client_reset(client: TestClient, data_dir: Path) -> None:
    payload = _upload(client, "persist.txt", b"persisted chroma record")
    persist_dir = chroma_path(get_settings())
    assert persist_dir.exists()
    assert persist_dir.is_relative_to(data_dir)

    reset_chroma_client()
    settings = get_settings()
    collection = get_collection(settings)
    chunk_id = payload["chunks"][0]["id"]
    stored = collection.get(ids=[chunk_id], include=["documents"])
    assert stored["ids"] == [chunk_id]
    assert stored["documents"] == ["persisted chroma record"]


def test_search_error_handling(client: TestClient) -> None:
    empty = client.post(SEARCH_URL, json={"query": "   "})
    assert empty.status_code == 400

    invalid_k = client.post(SEARCH_URL, json={"query": "hello", "top_k": 0})
    assert invalid_k.status_code == 422

    none = client.post(SEARCH_URL, json={"query": "nothing indexed yet"})
    assert none.status_code == 200
    assert none.json()["results"] == []


def test_query_rejects_wrong_vector_dimensions(client: TestClient) -> None:
    _upload(client, "notes.txt", b"dimension check")
    settings = get_settings()
    with pytest.raises(Exception, match="expected \\(384,\\)"):
        query_similar_chunks(np.ones(8, dtype=np.float32), settings, top_k=1)


def test_chunk_records_remain_on_disk(client: TestClient, data_dir: Path) -> None:
    payload = _upload(client, "notes.txt", b"json and numpy stay intact")
    settings = get_settings()
    chunks = load_chunk_records(settings, payload["id"])
    assert chunks is not None
    assert (data_dir / "embeddings" / f"{payload['id']}.npy").exists()
    assert (data_dir / "chunks" / f"{payload['id']}.json").exists()
