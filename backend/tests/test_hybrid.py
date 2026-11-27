from fastapi.testclient import TestClient

from app.services.hybrid import fuse_results, hybrid_search
from app.core.config import get_settings

UPLOAD_URL = "/api/v1/documents/upload"
HYBRID_URL = "/api/v1/search/hybrid"


def _upload(client: TestClient, name: str, body: bytes) -> dict:
    response = client.post(UPLOAD_URL, files={"file": (name, body, "text/plain")})
    assert response.status_code == 201
    return response.json()


def _semantic(chunk_id: str, **overrides) -> dict:
    match = {
        "chunk_id": chunk_id,
        "document_id": "doc-" + chunk_id,
        "filename": chunk_id + ".txt",
        "chunk_index": 0,
        "text": "semantic text " + chunk_id,
        "distance": 0.1,
        "similarity": 0.9,
    }
    match.update(overrides)
    return match


def _keyword(chunk_id: str, **overrides) -> dict:
    match = {
        "chunk_id": chunk_id,
        "document_id": "doc-" + chunk_id,
        "filename": chunk_id + ".txt",
        "chunk_index": 0,
        "text": "keyword text " + chunk_id,
        "score": 1.5,
    }
    match.update(overrides)
    return match


def test_rrf_score_calculation() -> None:
    semantic = [_semantic("a"), _semantic("b")]
    keyword = [_keyword("b"), _keyword("c")]
    fused = fuse_results(semantic, keyword, k=60)
    by_id = {item["chunk_id"]: item for item in fused}

    # a: semantic rank 1 only -> 1/61
    assert by_id["a"]["rrf_score"] == 1.0 / 61
    # b: semantic rank 2 + keyword rank 1 -> 1/62 + 1/61
    assert by_id["b"]["rrf_score"] == 1.0 / 62 + 1.0 / 61
    # c: keyword rank 2 only -> 1/62
    assert by_id["c"]["rrf_score"] == 1.0 / 62


def test_result_in_both_lists_ranks_first() -> None:
    semantic = [_semantic("shared"), _semantic("sem-only")]
    keyword = [_keyword("shared"), _keyword("kw-only")]
    fused = fuse_results(semantic, keyword, k=60)
    assert fused[0]["chunk_id"] == "shared"
    assert fused[0]["semantic_rank"] == 1
    assert fused[0]["keyword_rank"] == 1


def test_deduplication_by_chunk_id() -> None:
    semantic = [_semantic("dup")]
    keyword = [_keyword("dup")]
    fused = fuse_results(semantic, keyword, k=60)
    assert len(fused) == 1
    assert fused[0]["semantic_rank"] == 1
    assert fused[0]["keyword_rank"] == 1


def test_results_from_single_list_have_null_other_rank() -> None:
    fused = fuse_results([_semantic("only-sem")], [_keyword("only-kw")], k=60)
    by_id = {item["chunk_id"]: item for item in fused}
    assert by_id["only-sem"]["semantic_rank"] == 1
    assert by_id["only-sem"]["keyword_rank"] is None
    assert by_id["only-kw"]["keyword_rank"] == 1
    assert by_id["only-kw"]["semantic_rank"] is None
    # Both have identical RRF scores; deterministic order by chunk_id.
    assert [item["chunk_id"] for item in fused] == ["only-kw", "only-sem"]


def test_deterministic_ranking_for_tied_scores() -> None:
    # Identical inputs fused twice must produce identical ordering.
    semantic = [_semantic("m1"), _semantic("m2")]
    keyword = [_keyword("m2"), _keyword("m1")]
    first = fuse_results(semantic, keyword, k=60)
    second = fuse_results(semantic, keyword, k=60)
    assert [item["chunk_id"] for item in first] == [item["chunk_id"] for item in second]
    # m1 and m2 have symmetric scores; chunk_id breaks the tie deterministically.
    assert first[0]["rrf_score"] == first[1]["rrf_score"]
    assert first[0]["chunk_id"] < first[1]["chunk_id"]


def test_hybrid_search_empty_query_returns_empty(client: TestClient) -> None:
    assert hybrid_search("   ", get_settings()) == []


def test_hybrid_endpoint_exact_and_metadata(client: TestClient) -> None:
    payload = _upload(client, "notes.txt", b"A unique quokka appears in this chunk.")
    response = client.post(HYBRID_URL, json={"query": "quokka"})
    assert response.status_code == 200
    body = response.json()
    assert body["top_k"] == 5
    assert body["rrf_k"] == 60
    results = body["results"]
    assert results
    top = results[0]
    assert top["chunk_id"] == payload["chunks"][0]["id"]
    assert top["document_id"] == payload["id"]
    assert top["filename"] == "notes.txt"
    assert top["chunk_index"] == 0
    assert "quokka" in top["text"].lower()
    assert top["rrf_score"] > 0
    # The only chunk appears in both retrievers.
    assert top["semantic_rank"] == 1
    assert top["keyword_rank"] == 1


def test_hybrid_top_k_limits(client: TestClient) -> None:
    for name in ("a.txt", "b.txt", "c.txt"):
        _upload(client, name, f"hybridterm document {name}".encode())
    limited = client.post(HYBRID_URL, json={"query": "hybridterm", "top_k": 2})
    defaulted = client.post(HYBRID_URL, json={"query": "hybridterm"})
    assert limited.status_code == 200
    assert defaulted.status_code == 200
    assert len(limited.json()["results"]) == 2
    assert len(defaulted.json()["results"]) == 3


def test_hybrid_document_id_filtering(client: TestClient) -> None:
    first = _upload(client, "one.txt", b"sharedfilter term in first document")
    _upload(client, "two.txt", b"sharedfilter term in second document")
    response = client.post(
        HYBRID_URL,
        json={"query": "sharedfilter", "top_k": 5, "document_id": first["id"]},
    )
    assert response.status_code == 200
    results = response.json()["results"]
    assert results
    assert all(item["document_id"] == first["id"] for item in results)
    assert all(item["filename"] == "one.txt" for item in results)


def test_hybrid_empty_corpus_and_invalid_input(client: TestClient) -> None:
    empty = client.post(HYBRID_URL, json={"query": "nothing indexed yet"})
    assert empty.status_code == 200
    assert empty.json()["results"] == []

    whitespace = client.post(HYBRID_URL, json={"query": "   "})
    assert whitespace.status_code == 400

    invalid_k = client.post(HYBRID_URL, json={"query": "hello", "top_k": 0})
    assert invalid_k.status_code == 422

    _upload(client, "notes.txt", b"actual content lives here")
    # "!!!" produces no BM25 tokens, but semantic retrieval may still match;
    # the endpoint must respond gracefully either way.
    no_tokens = client.post(HYBRID_URL, json={"query": "!!!"})
    assert no_tokens.status_code == 200
    assert isinstance(no_tokens.json()["results"], list)


def test_hybrid_semantic_failure_still_returns_keyword_results(
    client: TestClient, monkeypatch
) -> None:
    _upload(client, "notes.txt", b"resilient keywordmatch content")

    from app.services.embeddings import EmbeddingError

    def _raise(*args, **kwargs):
        raise EmbeddingError("model missing", status_code=500)

    monkeypatch.setattr("app.services.hybrid.encode_query", _raise)
    response = client.post(HYBRID_URL, json={"query": "keywordmatch"})
    assert response.status_code == 200
    results = response.json()["results"]
    assert results
    assert results[0]["keyword_rank"] == 1
    assert results[0]["semantic_rank"] is None
