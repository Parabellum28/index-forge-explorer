"""Tests for the Ask IndexForge answer-generation pipeline and PDF export."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.llm import LLMError

ASK_URL = "/api/v1/ask"
PDF_URL = "/api/v1/ask/pdf"
UPLOAD_URL = "/api/v1/documents/upload"


def _upload_txt(client: TestClient, name: str, content: bytes) -> dict:
    response = client.post(
        UPLOAD_URL,
        files={"file": (name, content, "text/plain")},
    )
    assert response.status_code == 201
    return response.json()


def _fake_llm(monkeypatch: pytest.MonkeyPatch, answer: str = "Mock grounded answer [1].") -> None:
    monkeypatch.setattr(
        "app.services.llm._chat_completion",
        lambda settings, messages: answer,
    )


def _set_llm_key(monkeypatch: pytest.MonkeyPatch, key: str = "test-key") -> None:
    monkeypatch.setenv("LLM_API_KEY", key)
    get_settings.cache_clear()


def test_ask_hybrid_returns_answer_and_sources(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _set_llm_key(monkeypatch)
    _fake_llm(monkeypatch)
    doc = _upload_txt(client, "notes.txt", b"The capital of France is Paris. Paris is known for the Eiffel Tower.")

    response = client.post(ASK_URL, json={"query": "What is the capital of France?", "strategy": "hybrid", "top_k": 3, "rerank": False})
    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"] == "Mock grounded answer [1]."
    assert payload["llm_used"] is True
    assert payload["llm_model"]
    assert payload["context_chunks"] >= 1
    assert payload["sources"]
    source = payload["sources"][0]
    assert source["document_id"] == doc["id"]
    assert source["filename"] == "notes.txt"
    assert source["chunk_id"]


def test_ask_semantic_and_keyword_strategies(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _set_llm_key(monkeypatch)
    _fake_llm(monkeypatch)
    _upload_txt(client, "facts.txt", b"Water boils at 100 degrees Celsius at sea level.")

    for strategy in ("semantic", "keyword"):
        response = client.post(ASK_URL, json={"query": "When does water boil?", "strategy": strategy, "top_k": 3, "rerank": False})
        assert response.status_code == 200, strategy
        assert response.json()["strategy"] == strategy
        assert response.json()["llm_used"] is True


def test_ask_empty_retrieval_skips_llm(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _set_llm_key(monkeypatch)

    def _boom(settings, messages):  # pragma: no cover - should never be called
        raise AssertionError("LLM must not be called for empty retrieval")

    monkeypatch.setattr("app.services.llm._chat_completion", _boom)

    response = client.post(ASK_URL, json={"query": "zzzqqq nonexistent", "strategy": "keyword", "top_k": 3, "rerank": False})
    assert response.status_code == 200
    payload = response.json()
    assert payload["llm_used"] is False
    assert "cannot be found" in payload["answer"].lower()
    assert payload["sources"] == []


def test_ask_missing_api_key_returns_503(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "")
    get_settings.cache_clear()
    _upload_txt(client, "doc.txt", b"some content about retrieval")

    response = client.post(ASK_URL, json={"query": "retrieval", "strategy": "keyword", "top_k": 3, "rerank": False})
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()


def test_ask_llm_error_propagates_status(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _set_llm_key(monkeypatch)

    def _fail(settings, messages):
        raise LLMError("provider down", status_code=502)

    monkeypatch.setattr("app.services.llm._chat_completion", _fail)
    _upload_txt(client, "doc.txt", b"content about indexing pipelines")

    response = client.post(ASK_URL, json={"query": "indexing", "strategy": "keyword", "top_k": 3, "rerank": False})
    assert response.status_code == 502
    assert "provider down" in response.json()["detail"]


def test_ask_blank_query_rejected(client: TestClient) -> None:
    response = client.post(ASK_URL, json={"query": "", "strategy": "hybrid"})
    assert response.status_code == 422
    response = client.post(ASK_URL, json={"query": "   ", "strategy": "hybrid"})
    assert response.status_code == 400


def test_ask_invalid_strategy_rejected(client: TestClient) -> None:
    response = client.post(ASK_URL, json={"query": "hi", "strategy": "bogus"})
    assert response.status_code == 422


def test_pdf_endpoint_returns_pdf(client: TestClient) -> None:
    payload = {
        "query": "What is RAG?",
        "answer": "Retrieval-Augmented Generation combines search with LLM answers. " * 30,
        "sources": [
            {
                "chunk_id": "abc-123-def",
                "document_id": "doc-1",
                "filename": "paper.pdf",
                "chunk_index": 2,
                "score": 0.95,
            }
        ],
        "strategy": "hybrid",
        "top_k": 5,
        "rerank": True,
        "rerank_applied": True,
        "context_chunks": 1,
        "llm_model": "gpt-4o-mini",
        "generated_at": "2026-12-02T00:00:00+00:00",
    }
    response = client.post(PDF_URL, json=payload)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "indexforge-answer.pdf" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF")
    assert len(response.content) > 500


def test_pdf_long_answer_multiple_pages(client: TestClient) -> None:
    payload = {
        "query": "Long answer test",
        "answer": "Line of detailed answer content.\n" * 400,
        "sources": [],
        "strategy": "semantic",
        "top_k": 5,
        "rerank": False,
    }
    response = client.post(PDF_URL, json=payload)
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")
    # Multiple pages => larger file and /Type /Page occurrences > 1
    assert response.content.count(b"/Type /Page") >= 2


def test_pdf_missing_query_rejected(client: TestClient) -> None:
    response = client.post(PDF_URL, json={"query": "", "answer": "x"})
    assert response.status_code == 422
