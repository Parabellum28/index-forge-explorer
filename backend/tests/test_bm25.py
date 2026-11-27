from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.bm25 import (
    bm25_index_path,
    corpus_signature,
    get_bm25_index,
    rebuild_bm25_index,
    reset_bm25_index,
    tokenize,
)

UPLOAD_URL = "/api/v1/documents/upload"
KEYWORD_URL = "/api/v1/search/keyword"


def _upload(client: TestClient, name: str, body: bytes) -> dict:
    response = client.post(UPLOAD_URL, files={"file": (name, body, "text/plain")})
    assert response.status_code == 201
    return response.json()


def test_tokenize_normalizes_case_and_keeps_identifiers() -> None:
    tokens = tokenize("IndexForge user_id all-MiniLM-L6-v2 chroma.collection!")
    assert tokens == ["indexforge", "user_id", "all-minilm-l6-v2", "chroma.collection"]


def test_exact_keyword_matching(client: TestClient) -> None:
    payload = _upload(client, "notes.txt", b"A unique xylophone appears in this chunk.")
    response = client.post(KEYWORD_URL, json={"query": "xylophone"})
    assert response.status_code == 200
    results = response.json()["results"]
    assert results
    assert results[0]["chunk_id"] == payload["chunks"][0]["id"]
    assert "xylophone" in results[0]["text"].lower()
    assert results[0]["score"] > 0


def test_case_normalization(client: TestClient) -> None:
    _upload(client, "notes.txt", b"IndexForge retrieval infrastructure")
    response = client.post(KEYWORD_URL, json={"query": "indexforge"})
    assert response.status_code == 200
    assert response.json()["results"][0]["filename"] == "notes.txt"


def test_technical_identifier_handling(client: TestClient) -> None:
    _upload(client, "code.txt", b"Persist the user_id with all-MiniLM-L6-v2 embeddings.")
    user_id = client.post(KEYWORD_URL, json={"query": "user_id"})
    model = client.post(KEYWORD_URL, json={"query": "all-MiniLM-L6-v2"})
    assert user_id.status_code == 200
    assert model.status_code == 200
    assert user_id.json()["results"][0]["filename"] == "code.txt"
    assert model.json()["results"][0]["filename"] == "code.txt"


def test_ranking_order(client: TestClient) -> None:
    frequent = _upload(client, "many.txt", b"widget widget widget")
    rare = _upload(client, "once.txt", b"widget appears once among several other filler words")
    response = client.post(KEYWORD_URL, json={"query": "widget", "top_k": 5})
    assert response.status_code == 200
    results = response.json()["results"]
    assert [item["filename"] for item in results[:2]] == ["many.txt", "once.txt"]
    assert results[0]["document_id"] == frequent["id"]
    assert results[1]["document_id"] == rare["id"]
    assert results[0]["score"] > results[1]["score"]


def test_top_k_limits(client: TestClient) -> None:
    _upload(client, "a.txt", b"keyword corpus alpha")
    _upload(client, "b.txt", b"keyword corpus beta")
    _upload(client, "c.txt", b"keyword corpus gamma")
    limited = client.post(KEYWORD_URL, json={"query": "keyword", "top_k": 2})
    defaulted = client.post(KEYWORD_URL, json={"query": "keyword"})
    assert limited.status_code == 200
    assert defaulted.status_code == 200
    assert len(limited.json()["results"]) == 2
    assert len(defaulted.json()["results"]) == 3
    assert defaulted.json()["top_k"] == 5


def test_document_id_filtering(client: TestClient) -> None:
    first = _upload(client, "one.txt", b"shared term in first document")
    _upload(client, "two.txt", b"shared term in second document")
    response = client.post(
        KEYWORD_URL,
        json={"query": "shared", "top_k": 5, "document_id": first["id"]},
    )
    assert response.status_code == 200
    results = response.json()["results"]
    assert results
    assert all(item["document_id"] == first["id"] for item in results)
    assert all(item["filename"] == "one.txt" for item in results)


def test_persistence_and_rebuild(client: TestClient, data_dir: Path) -> None:
    first = _upload(client, "first.txt", b"alpha token only")
    settings = get_settings()
    index_path = bm25_index_path(settings)
    assert index_path.exists()
    assert index_path.is_relative_to(data_dir)
    first_signature = corpus_signature(settings)

    reset_bm25_index()
    loaded = get_bm25_index(settings)
    assert loaded.signature == first_signature
    assert any(record["document_id"] == first["id"] for record in loaded.records)

    second = _upload(client, "second.txt", b"beta token only")
    rebuilt = get_bm25_index(settings)
    assert rebuilt.signature != first_signature
    assert {record["document_id"] for record in rebuilt.records} == {first["id"], second["id"]}

    response = client.post(KEYWORD_URL, json={"query": "beta"})
    assert response.json()["results"][0]["document_id"] == second["id"]


def test_empty_corpus_and_invalid_input(client: TestClient) -> None:
    empty = client.post(KEYWORD_URL, json={"query": "nothing indexed yet"})
    assert empty.status_code == 200
    assert empty.json()["results"] == []

    whitespace = client.post(KEYWORD_URL, json={"query": "   "})
    assert whitespace.status_code == 400

    invalid_k = client.post(KEYWORD_URL, json={"query": "hello", "top_k": 0})
    assert invalid_k.status_code == 422

    punctuation = _upload(client, "notes.txt", b"actual content lives here")
    no_tokens = client.post(KEYWORD_URL, json={"query": "!!!"})
    assert punctuation["id"]
    assert no_tokens.status_code == 200
    assert no_tokens.json()["results"] == []


def test_rebuild_helper_writes_index(client: TestClient) -> None:
    _upload(client, "notes.txt", b"rebuild helper coverage")
    reset_bm25_index()
    settings = get_settings()
    rebuilt = rebuild_bm25_index(settings)
    assert rebuilt.model is not None
    assert len(rebuilt.records) == 1
