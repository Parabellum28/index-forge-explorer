import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.evaluation import (
    EvaluationError,
    create_dataset,
    datasets_dir,
    mrr,
    precision_at_k,
    recall_at_k,
    results_dir,
    run_evaluation,
    validate_queries,
)

UPLOAD_URL = "/api/v1/documents/upload"
DATASETS_URL = "/api/v1/evaluations/datasets"
RUN_URL = "/api/v1/evaluations/run"


def _upload(client: TestClient, name: str, body: bytes) -> dict:
    response = client.post(UPLOAD_URL, files={"file": (name, body, "text/plain")})
    assert response.status_code == 201
    return response.json()


def _dataset_payload(queries: list[dict]) -> dict:
    return {"name": "test-set", "queries": queries}


def test_metric_definitions() -> None:
    retrieved = ["a", "b", "c", "d"]
    relevant = {"b", "d", "z"}
    assert precision_at_k(retrieved, relevant, 4) == 0.5
    assert recall_at_k(retrieved, relevant, 4) == 2 / 3
    assert mrr(retrieved, relevant) == 0.5
    assert mrr(["x", "y"], relevant) == 0.0
    assert precision_at_k([], relevant, 5) == 0.0
    assert recall_at_k([], relevant, 5) == 0.0


def test_validate_queries_rejects_empty_and_unlabelled() -> None:
    with pytest.raises(EvaluationError):
        validate_queries([])
    with pytest.raises(EvaluationError, match="empty"):
        validate_queries([{"query": "  ", "relevant_chunk_ids": ["x"]}])
    with pytest.raises(EvaluationError, match="empty chunk id"):
        validate_queries([{"query": "q", "relevant_chunk_ids": ["  "]}])
    ok = validate_queries([{"query": "q", "relevant_chunk_ids": ["c1"]}])
    assert ok == [{"query": "q", "relevant_chunk_ids": ["c1"]}]
    # Queries may be collected before ground-truth labels are assigned.
    unlabelled = validate_queries([{"query": "q", "relevant_chunk_ids": []}])
    assert unlabelled == [{"query": "q", "relevant_chunk_ids": []}]
    missing = validate_queries([{"query": "q"}])
    assert missing == [{"query": "q", "relevant_chunk_ids": []}]


def test_create_and_list_datasets(client: TestClient, data_dir: Path) -> None:
    response = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "alpha", "relevant_chunk_ids": ["c1"]}]),
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["name"] == "test-set"
    assert payload["query_count"] == 1
    assert (data_dir / "evaluations" / "datasets" / f"{payload['id']}.json").exists()

    listed = client.get(DATASETS_URL)
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [payload["id"]]


def test_create_dataset_validation_errors(client: TestClient) -> None:
    empty_queries = client.post(DATASETS_URL, json={"name": "x", "queries": []})
    assert empty_queries.status_code == 422

    unlabelled = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "q", "relevant_chunk_ids": []}]),
    )
    assert unlabelled.status_code == 201

    blank_name = client.post(
        DATASETS_URL,
        json={"name": "  ", "queries": [{"query": "q", "relevant_chunk_ids": ["c"]}]},
    )
    assert blank_name.status_code == 400


def test_run_evaluation_all_strategies(client: TestClient) -> None:
    doc = _upload(client, "notes.txt", b"evaluation target keyword appears here")
    chunk_id = doc["chunks"][0]["id"]
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload(
            [{"query": "evaluation target", "relevant_chunk_ids": [chunk_id]}]
        ),
    )
    dataset_id = created.json()["id"]

    response = client.post(RUN_URL, json={"dataset_id": dataset_id, "k": 5})
    assert response.status_code == 200
    report = response.json()
    assert report["dataset_id"] == dataset_id
    assert report["k"] == 5
    assert report["query_count"] == 1
    assert set(report["strategies"]) == {"semantic", "bm25", "hybrid", "hybrid_rerank"}
    assert set(report["aggregate"]) == set(report["strategies"])

    for strategy in report["strategies"]:
        metrics = report["aggregate"][strategy]
        assert 0.0 <= metrics["precision_at_k"] <= 1.0
        assert 0.0 <= metrics["recall_at_k"] <= 1.0
        assert 0.0 <= metrics["mrr"] <= 1.0

    # The labelled chunk is the only chunk; every strategy should retrieve it.
    for strategy in report["strategies"]:
        per_query = report["per_query"][0]["strategies"][strategy]
        assert per_query["retrieved_chunk_ids"][0] == chunk_id
        assert per_query["precision_at_k"] == pytest.approx(0.2)
        assert per_query["recall_at_k"] == pytest.approx(1.0)
        assert per_query["mrr"] == pytest.approx(1.0)


def test_run_evaluation_no_relevant_results(client: TestClient) -> None:
    _upload(client, "notes.txt", b"some unrelated content")
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload(
            [{"query": "evaluation target", "relevant_chunk_ids": ["missing-chunk-id"]}]
        ),
    )
    response = client.post(RUN_URL, json={"dataset_id": created.json()["id"]})
    assert response.status_code == 200
    report = response.json()
    for strategy in report["strategies"]:
        metrics = report["aggregate"][strategy]
        assert metrics["precision_at_k"] == 0.0
        assert metrics["recall_at_k"] == 0.0
        assert metrics["mrr"] == 0.0


def test_end_to_end_inspector_collect_label_run(client: TestClient) -> None:
    """Full workflow: inspect query → append to dataset → label → run → aggregate."""
    doc = _upload(
        client,
        "resume-guide.txt",
        b"the deployment pipeline uses blue green releases on kubernetes",
    )
    chunk_id = doc["chunks"][0]["id"]

    # 1-2. Retrieval Inspector search returns the canonical chunk id.
    inspect = client.post(
        "/api/v1/search/inspect",
        json={"query": "deployment pipeline kubernetes", "top_k": 5, "rerank": False},
    )
    assert inspect.status_code == 200
    report = inspect.json()
    retrieved_ids = {m["chunk_id"] for m in report["final"]}
    assert chunk_id in retrieved_ids

    # 3-4. Add to Evaluation saves the exact query text, unlabelled.
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload(
            [{"query": "seed labelled question", "relevant_chunk_ids": [chunk_id]}]
        ),
    )
    dataset_id = created.json()["id"]
    appended = client.post(
        f"{DATASETS_URL}/{dataset_id}/queries",
        json={"query": report["query"], "relevant_chunk_ids": []},
    )
    assert appended.status_code == 200
    assert appended.json()["queries"][1]["query"] == report["query"]
    assert appended.json()["queries"][1]["relevant_chunk_ids"] == []

    # Dataset GET immediately after append reflects the new question.
    detail = client.get(f"{DATASETS_URL}/{dataset_id}")
    assert len(detail.json()["queries"]) == 2

    # 5. Relabel via PUT assigns the canonical full chunk UUID.
    queries = detail.json()["queries"]
    queries[1]["relevant_chunk_ids"] = [chunk_id]
    updated = client.put(
        f"{DATASETS_URL}/{dataset_id}",
        json={"name": detail.json()["name"], "queries": queries},
    )
    assert updated.status_code == 200
    assert updated.json()["queries"][1]["relevant_chunk_ids"] == [chunk_id]

    # 6-8. Run evaluation: all four strategies, same questions, real metrics.
    run = client.post(RUN_URL, json={"dataset_id": dataset_id, "k": 5})
    assert run.status_code == 200
    eval_report = run.json()
    assert eval_report["query_count"] == 2
    assert [q["query"] for q in eval_report["per_query"]] == [
        "seed labelled question",
        report["query"],
    ]
    assert set(eval_report["strategies"]) == {
        "semantic",
        "bm25",
        "hybrid",
        "hybrid_rerank",
    }
    # Aggregate equals the mean of per-query metrics for every strategy.
    for strategy in eval_report["strategies"]:
        for metric in ("precision_at_k", "recall_at_k", "mrr"):
            expected = sum(
                q["strategies"][strategy][metric] for q in eval_report["per_query"]
            ) / eval_report["query_count"]
            assert eval_report["aggregate"][strategy][metric] == pytest.approx(expected)
        # The labelled chunk is retrieved first by keyword-driven strategies.
        bm25_result = eval_report["per_query"][1]["strategies"]["bm25"]
        assert bm25_result["retrieved_chunk_ids"][0] == chunk_id
        assert bm25_result["mrr"] == pytest.approx(1.0)


def test_delete_dataset_success_and_persistence(client: TestClient, data_dir: Path) -> None:
    first = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "one", "relevant_chunk_ids": []}]),
    ).json()
    second = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "two", "relevant_chunk_ids": []}]),
    ).json()

    response = client.delete(f"{DATASETS_URL}/{first['id']}")
    assert response.status_code == 204

    # File is gone from persistent storage.
    assert not (datasets_dir(get_settings()) / f"{first['id']}.json").exists()
    # Other datasets and the list are unaffected.
    remaining = client.get(DATASETS_URL).json()
    assert first["id"] not in {item["id"] for item in remaining}
    assert second["id"] in {item["id"] for item in remaining}
    # Deleted dataset no longer loads or runs.
    assert client.get(f"{DATASETS_URL}/{first['id']}").status_code == 404
    assert client.post(RUN_URL, json={"dataset_id": first["id"]}).status_code == 404


def test_delete_dataset_not_found(client: TestClient) -> None:
    response = client.delete(f"{DATASETS_URL}/does-not-exist")
    assert response.status_code == 404


def test_run_evaluation_persistence_and_missing_dataset(client: TestClient, data_dir: Path) -> None:
    doc = _upload(client, "notes.txt", b"persisted evaluation run")
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload(
            [{"query": "persisted", "relevant_chunk_ids": [doc["chunks"][0]["id"]]}]
        ),
    )
    dataset_id = created.json()["id"]
    report = client.post(RUN_URL, json={"dataset_id": dataset_id}).json()
    assert (data_dir / "evaluations" / "results" / f"{report['id']}.json").exists()

    missing = client.post(
        RUN_URL, json={"dataset_id": "00000000-0000-0000-0000-000000000000"}
    )
    assert missing.status_code == 404


def test_run_evaluation_k_validation(client: TestClient) -> None:
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "q", "relevant_chunk_ids": ["c"]}]),
    )
    bad = client.post(RUN_URL, json={"dataset_id": created.json()["id"], "k": 0})
    assert bad.status_code == 422


def test_run_evaluation_service_direct(client: TestClient) -> None:
    doc = _upload(client, "notes.txt", b"direct service evaluation")
    settings = get_settings()
    dataset = create_dataset(
        "direct",
        [{"query": "direct", "relevant_chunk_ids": [doc["chunks"][0]["id"]]}],
        settings,
    )
    report = run_evaluation(dataset["id"], settings, k=3)
    assert report["k"] == 3
    assert report["aggregate"]["bm25"]["mrr"] == pytest.approx(1.0)
    assert results_dir(settings).exists()
    assert datasets_dir(settings).exists()


def test_resolve_labels_exact_prefix_missing_ambiguous() -> None:
    from app.services.evaluation import resolve_labels

    indexed = {"abcdef12-0000-0000-0000-000000000001", "abcdef12-0000-0000-0000-000000000002", "99999999-ffff"}
    resolved, missing, warnings = resolve_labels(
        ["abcdef12-0000-0000-0000-000000000001", "99999999", "deadbeef", "abcdef12"],
        indexed,
    )
    assert resolved == ["abcdef12-0000-0000-0000-000000000001", "99999999-ffff"]
    assert missing == ["deadbeef", "abcdef12"]
    assert any("resolved to full chunk id" in w for w in warnings)
    assert any("ambiguous" in w for w in warnings)
    assert any("does not exist" in w for w in warnings)


def test_run_evaluation_truncated_label_resolves(client: TestClient) -> None:
    doc = _upload(client, "notes.txt", b"truncated label target keyword")
    full_id = doc["chunks"][0]["id"]
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload(
            [{"query": "truncated label target", "relevant_chunk_ids": [full_id[:8]]}]
        ),
    )
    report = client.post(RUN_URL, json={"dataset_id": created.json()["id"], "k": 5}).json()
    per_query = report["per_query"][0]
    assert per_query["relevant_chunk_ids"] == [full_id]
    assert per_query["missing_chunk_ids"] == []
    assert any("resolved to full chunk id" in w for w in report["warnings"])
    assert report["aggregate"]["bm25"]["mrr"] == pytest.approx(1.0)


def test_run_evaluation_missing_label_warns_not_silent(client: TestClient) -> None:
    _upload(client, "notes.txt", b"content for missing label test")
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload(
            [{"query": "missing label test", "relevant_chunk_ids": ["stale-id-from-old-ingest"]}]
        ),
    )
    report = client.post(RUN_URL, json={"dataset_id": created.json()["id"], "k": 5}).json()
    assert report["per_query"][0]["missing_chunk_ids"] == ["stale-id-from-old-ingest"]
    assert report["per_query"][0]["relevant_chunk_ids"] == []
    assert any("does not exist in the current index" in w for w in report["warnings"])
    assert any("no valid relevant chunk ids" in w for w in report["warnings"])


def test_indexed_chunks_and_dataset_update(client: TestClient) -> None:
    doc = _upload(client, "notes.txt", b"relabel me please")
    chunk_id = doc["chunks"][0]["id"]

    chunks = client.get("/api/v1/evaluations/indexed-chunks")
    assert chunks.status_code == 200
    ids = [item["chunk_id"] for item in chunks.json()]
    assert chunk_id in ids

    created = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "relabel", "relevant_chunk_ids": ["old-id"]}]),
    )
    dataset_id = created.json()["id"]

    detail = client.get(f"/api/v1/evaluations/datasets/{dataset_id}")
    assert detail.status_code == 200
    assert detail.json()["queries"][0]["relevant_chunk_ids"] == ["old-id"]

    updated = client.put(
        f"/api/v1/evaluations/datasets/{dataset_id}",
        json={
            "queries": [{"query": "relabel", "relevant_chunk_ids": [chunk_id]}],
        },
    )
    assert updated.status_code == 200
    assert updated.json()["queries"][0]["relevant_chunk_ids"] == [chunk_id]

    report = client.post(RUN_URL, json={"dataset_id": dataset_id, "k": 5}).json()
    assert report["warnings"] == []
    assert report["aggregate"]["bm25"]["mrr"] == pytest.approx(1.0)


def test_update_dataset_delete_questions_persists(client: TestClient) -> None:
    doc = _upload(client, "notes.txt", b"delete questions persistence check")
    chunk_id = doc["chunks"][0]["id"]
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload(
            [
                {"query": "old question one", "relevant_chunk_ids": [chunk_id]},
                {"query": "old question two", "relevant_chunk_ids": [chunk_id]},
                {"query": "old question three", "relevant_chunk_ids": [chunk_id]},
            ]
        ),
    )
    dataset_id = created.json()["id"]

    updated = client.put(
        f"/api/v1/evaluations/datasets/{dataset_id}",
        json={
            "queries": [
                {"query": "new question alpha", "relevant_chunk_ids": [chunk_id]},
                {"query": "new question beta", "relevant_chunk_ids": [chunk_id]},
            ]
        },
    )
    assert updated.status_code == 200
    assert len(updated.json()["queries"]) == 2

    detail = client.get(f"/api/v1/evaluations/datasets/{dataset_id}")
    assert [q["query"] for q in detail.json()["queries"]] == [
        "new question alpha",
        "new question beta",
    ]

    report = client.post(RUN_URL, json={"dataset_id": dataset_id, "k": 5}).json()
    assert report["query_count"] == 2
    assert [item["query"] for item in report["per_query"]] == [
        "new question alpha",
        "new question beta",
    ]


def test_update_dataset_rejects_empty_queries(client: TestClient) -> None:
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "q", "relevant_chunk_ids": ["c"]}]),
    )
    response = client.put(
        f"/api/v1/evaluations/datasets/{created.json()['id']}",
        json={"queries": []},
    )
    assert response.status_code == 422


def test_append_query_to_dataset(client: TestClient) -> None:
    doc = _upload(client, "notes.txt", b"append query target content")
    chunk_id = doc["chunks"][0]["id"]
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "first question", "relevant_chunk_ids": [chunk_id]}]),
    )
    dataset_id = created.json()["id"]

    appended = client.post(
        f"/api/v1/evaluations/datasets/{dataset_id}/queries",
        json={"query": "second question from inspector"},
    )
    assert appended.status_code == 200
    queries = appended.json()["queries"]
    assert len(queries) == 2
    assert queries[1]["query"] == "second question from inspector"
    assert queries[1]["relevant_chunk_ids"] == []

    detail = client.get(f"/api/v1/evaluations/datasets/{dataset_id}")
    assert len(detail.json()["queries"]) == 2

    duplicate = client.post(
        f"/api/v1/evaluations/datasets/{dataset_id}/queries",
        json={"query": "  FIRST QUESTION  "},
    )
    assert duplicate.status_code == 409

    missing = client.post(
        "/api/v1/evaluations/datasets/00000000-0000-0000-0000-000000000000/queries",
        json={"query": "q"},
    )
    assert missing.status_code == 404


def test_append_query_with_labels_and_run(client: TestClient) -> None:
    doc = _upload(client, "notes.txt", b"labelled append evaluation target")
    chunk_id = doc["chunks"][0]["id"]
    created = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "seed question", "relevant_chunk_ids": [chunk_id]}]),
    )
    dataset_id = created.json()["id"]

    client.post(
        f"/api/v1/evaluations/datasets/{dataset_id}/queries",
        json={"query": "appended labelled question", "relevant_chunk_ids": [chunk_id]},
    )
    report = client.post(RUN_URL, json={"dataset_id": dataset_id, "k": 5}).json()
    assert report["query_count"] == 2
    assert report["per_query"][1]["query"] == "appended labelled question"
    assert report["per_query"][1]["relevant_chunk_ids"] == [chunk_id]


def test_update_dataset_missing_404(client: TestClient) -> None:
    response = client.put(
        "/api/v1/evaluations/datasets/00000000-0000-0000-0000-000000000000",
        json={"queries": [{"query": "q", "relevant_chunk_ids": ["c"]}]},
    )
    assert response.status_code == 404
