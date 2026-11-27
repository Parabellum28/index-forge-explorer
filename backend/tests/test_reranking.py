from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.reranking import get_cross_encoder, rerank_candidates, reset_rerank_model

UPLOAD_URL = "/api/v1/documents/upload"
HYBRID_URL = "/api/v1/search/hybrid"


def _upload(client: TestClient, name: str, body: bytes) -> dict:
    response = client.post(UPLOAD_URL, files={"file": (name, body, "text/plain")})
    assert response.status_code == 201
    return response.json()


def _candidate(chunk_id: str, text: str, rrf: float = 0.01) -> dict:
    return {
        "chunk_id": chunk_id,
        "document_id": "doc-" + chunk_id,
        "filename": chunk_id + ".txt",
        "chunk_index": 0,
        "text": text,
        "semantic_rank": 1,
        "keyword_rank": 1,
        "rrf_score": rrf,
    }


class FakeCrossEncoder:
    """Scores pairs by a lookup on the chunk text; records instantiations."""

    instances: list["FakeCrossEncoder"] = []
    scores: dict[str, float] = {}
    fail: bool = False

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        FakeCrossEncoder.instances.append(self)

    def predict(self, pairs, **kwargs):
        if FakeCrossEncoder.fail:
            raise RuntimeError("cross-encoder exploded")
        return [FakeCrossEncoder.scores.get(text, 0.0) for _query, text in pairs]


def _install_fake(monkeypatch) -> None:
    FakeCrossEncoder.instances = []
    FakeCrossEncoder.scores = {}
    FakeCrossEncoder.fail = False
    reset_rerank_model()
    monkeypatch.setattr(
        "app.services.reranking._create_cross_encoder",
        lambda model_name: FakeCrossEncoder(model_name),
    )


def test_rerank_reorders_by_cross_encoder_score(monkeypatch) -> None:
    _install_fake(monkeypatch)
    settings = get_settings()
    candidates = [
        _candidate("low", "irrelevant filler text", rrf=0.02),
        _candidate("high", "perfectly relevant answer text", rrf=0.01),
    ]
    FakeCrossEncoder.scores = {"irrelevant filler text": 0.1, "perfectly relevant answer text": 0.9}

    ranked, applied, fallback = rerank_candidates("query", candidates, settings)
    assert applied is True
    assert fallback is False
    assert [item["chunk_id"] for item in ranked] == ["high", "low"]
    assert ranked[0]["rerank_score"] == 0.9
    assert ranked[0]["original_rrf_score"] == 0.01
    assert ranked[1]["rerank_score"] == 0.1


def test_rerank_preserves_metadata(monkeypatch) -> None:
    _install_fake(monkeypatch)
    settings = get_settings()
    candidates = [_candidate("keep", "some chunk text")]
    ranked, applied, _ = rerank_candidates("q", candidates, settings)
    assert applied is True
    item = ranked[0]
    for key in ("chunk_id", "document_id", "filename", "chunk_index", "text", "rrf_score",
                "semantic_rank", "keyword_rank"):
        assert item[key] == candidates[0][key]
    assert "rerank_score" in item
    assert "original_rrf_score" in item


def test_model_is_cached_across_calls(monkeypatch) -> None:
    _install_fake(monkeypatch)
    settings = get_settings()
    candidates = [_candidate("a", "text a")]
    rerank_candidates("q", candidates, settings)
    rerank_candidates("q", candidates, settings)
    assert len(FakeCrossEncoder.instances) == 1
    assert get_cross_encoder(settings) is FakeCrossEncoder.instances[0]


def test_candidate_limit_only_scores_head(monkeypatch) -> None:
    _install_fake(monkeypatch)
    settings = get_settings()
    monkeypatch.setattr(settings, "rerank_candidate_limit", 1)
    candidates = [
        _candidate("first", "text one"),
        _candidate("second", "text two"),
    ]
    FakeCrossEncoder.scores = {"text one": 0.5, "text two": 9.9}
    ranked, applied, _ = rerank_candidates("q", candidates, settings)
    assert applied is True
    # Only the head was scored; the tail keeps its original position.
    assert ranked[0]["chunk_id"] == "first"
    assert "rerank_score" in ranked[0]
    assert ranked[1]["chunk_id"] == "second"
    assert "rerank_score" not in ranked[1]


def test_failure_falls_back_to_original_order(monkeypatch) -> None:
    _install_fake(monkeypatch)
    FakeCrossEncoder.fail = True
    settings = get_settings()
    candidates = [_candidate("a", "text a"), _candidate("b", "text b")]
    ranked, applied, fallback = rerank_candidates("q", candidates, settings)
    assert applied is False
    assert fallback is True
    assert [item["chunk_id"] for item in ranked] == ["a", "b"]
    assert "rerank_score" not in ranked[0]


def test_empty_candidates(monkeypatch) -> None:
    _install_fake(monkeypatch)
    ranked, applied, fallback = rerank_candidates("q", [], get_settings())
    assert ranked == []
    assert applied is False
    assert fallback is False


def test_endpoint_rerank_disabled_by_default(client: TestClient) -> None:
    _upload(client, "notes.txt", b"plain hybrid content")
    response = client.post(HYBRID_URL, json={"query": "hybrid"})
    assert response.status_code == 200
    body = response.json()
    assert body["rerank_applied"] is False
    assert body["rerank_fallback"] is False
    assert all(item["rerank_score"] is None for item in body["results"])


def test_endpoint_rerank_applied(client: TestClient, monkeypatch) -> None:
    _install_fake(monkeypatch)
    _upload(client, "alpha.txt", b"alpha chunk about widgets")
    _upload(client, "beta.txt", b"beta chunk about widgets")
    FakeCrossEncoder.scores = {
        "alpha chunk about widgets": 0.2,
        "beta chunk about widgets": 0.8,
    }
    response = client.post(HYBRID_URL, json={"query": "widgets", "rerank": True})
    assert response.status_code == 200
    body = response.json()
    assert body["rerank_applied"] is True
    assert body["rerank_fallback"] is False
    results = body["results"]
    assert results
    assert results[0]["filename"] == "beta.txt"
    assert results[0]["rerank_score"] == 0.8
    assert results[0]["original_rrf_score"] == results[0]["rrf_score"]
    assert results[0]["chunk_id"]
    assert results[0]["document_id"]


def test_endpoint_rerank_failure_falls_back(client: TestClient, monkeypatch) -> None:
    _install_fake(monkeypatch)
    FakeCrossEncoder.fail = True
    _upload(client, "notes.txt", b"fallback hybrid content")
    response = client.post(HYBRID_URL, json={"query": "fallback", "rerank": True})
    assert response.status_code == 200
    body = response.json()
    assert body["rerank_applied"] is False
    assert body["rerank_fallback"] is True
    assert body["results"]
    assert all(item["rerank_score"] is None for item in body["results"])
