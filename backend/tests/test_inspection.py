from fastapi.testclient import TestClient

from app.services.inspection import inspect_search
from app.core.config import get_settings

UPLOAD_URL = "/api/v1/documents/upload"
INSPECT_URL = "/api/v1/search/inspect"


def _upload(client: TestClient, name: str, body: bytes) -> dict:
    response = client.post(UPLOAD_URL, files={"file": (name, body, "text/plain")})
    assert response.status_code == 201
    return response.json()


def test_inspect_response_structure(client: TestClient) -> None:
    payload = _upload(client, "notes.txt", b"A unique pangolin appears in this chunk.")
    response = client.post(INSPECT_URL, json={"query": "pangolin", "top_k": 5})
    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "pangolin"
    assert body["top_k"] == 5
    assert body["rerank"] is True
    for leg in ("semantic", "keyword", "hybrid", "final"):
        assert leg in body
        for item in body[leg]:
            assert item["rank"] >= 1
            assert item["chunk_id"]
            assert item["document_id"]
            assert item["filename"]
            assert isinstance(item["chunk_index"], int)
            assert item["text"]

    chunk_id = payload["chunks"][0]["id"]
    assert body["keyword"][0]["chunk_id"] == chunk_id
    assert body["keyword"][0]["score"] > 0
    assert body["hybrid"][0]["rrf_score"] > 0
    assert body["hybrid"][0]["semantic_rank"] == 1
    assert body["hybrid"][0]["keyword_rank"] == 1
    # rerank defaults to true; with the real model absent in tests the
    # fallback path may engage, but structure must stay consistent.
    assert isinstance(body["rerank_applied"], bool)
    assert isinstance(body["rerank_fallback"], bool)


def test_inspect_rerank_disabled(client: TestClient) -> None:
    _upload(client, "notes.txt", b"plain inspectable content")
    response = client.post(INSPECT_URL, json={"query": "inspectable", "rerank": False})
    assert response.status_code == 200
    body = response.json()
    assert body["rerank"] is False
    assert body["rerank_applied"] is False
    assert body["rerank_fallback"] is False
    assert body["final"] == body["hybrid"]


def test_inspect_scores_match_retrieval_services(client: TestClient) -> None:
    _upload(client, "notes.txt", b"corroborate the inspection pipeline")
    settings = get_settings()
    report = inspect_search("corroborate", settings, top_k=5, rerank=False)
    # Hybrid leg must equal the fused ranking produced by the same services.
    from app.services.hybrid import hybrid_search

    expected = hybrid_search("corroborate", settings, top_k=5)
    assert [item["chunk_id"] for item in report["hybrid"]] == [
        item["chunk_id"] for item in expected
    ]
    assert [item["rrf_score"] for item in report["hybrid"]] == [
        item["rrf_score"] for item in expected
    ]


def test_inspect_document_id_filtering(client: TestClient) -> None:
    first = _upload(client, "one.txt", b"filterme term in first document")
    _upload(client, "two.txt", b"filterme term in second document")
    response = client.post(
        INSPECT_URL,
        json={"query": "filterme", "document_id": first["id"], "rerank": False},
    )
    assert response.status_code == 200
    body = response.json()
    for leg in ("semantic", "keyword", "hybrid", "final"):
        assert all(item["document_id"] == first["id"] for item in body[leg])
        assert all(item["filename"] == "one.txt" for item in body[leg])


def test_inspect_empty_results_and_invalid_input(client: TestClient) -> None:
    empty = client.post(INSPECT_URL, json={"query": "nothing indexed yet"})
    assert empty.status_code == 200
    body = empty.json()
    assert body["semantic"] == []
    assert body["keyword"] == []
    assert body["hybrid"] == []
    assert body["final"] == []

    whitespace = client.post(INSPECT_URL, json={"query": "   "})
    assert whitespace.status_code == 400

    invalid_k = client.post(INSPECT_URL, json={"query": "hello", "top_k": 0})
    assert invalid_k.status_code == 422


def test_inspect_partial_failure_semantic_down(
    client: TestClient, monkeypatch
) -> None:
    _upload(client, "notes.txt", b"resilient inspect keywordmatch")

    from app.services.embeddings import EmbeddingError

    def _raise(*args, **kwargs):
        raise EmbeddingError("model missing", status_code=500)

    monkeypatch.setattr("app.services.hybrid.encode_query", _raise)
    response = client.post(INSPECT_URL, json={"query": "keywordmatch", "rerank": False})
    assert response.status_code == 200
    body = response.json()
    assert body["semantic"] == []
    assert body["keyword"]
    assert body["hybrid"]
    assert body["final"]


def test_inspect_rerank_failure_fallback(client: TestClient, monkeypatch) -> None:
    _upload(client, "notes.txt", b"fallback inspect content")

    from app.services.reranking import rerank_candidates as real_rerank

    def _fallback(query, candidates, settings):
        return list(candidates), False, True

    monkeypatch.setattr("app.services.inspection.rerank_candidates", _fallback)
    response = client.post(INSPECT_URL, json={"query": "fallback", "rerank": True})
    assert response.status_code == 200
    body = response.json()
    assert body["rerank"] is True
    assert body["rerank_applied"] is False
    assert body["rerank_fallback"] is True
    assert body["final"] == body["hybrid"]
