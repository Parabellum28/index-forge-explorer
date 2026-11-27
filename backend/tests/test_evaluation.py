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
    with pytest.raises(EvaluationError, match="no relevant chunk labels"):
        validate_queries([{"query": "q", "relevant_chunk_ids": []}])
    with pytest.raises(EvaluationError, match="empty chunk id"):
        validate_queries([{"query": "q", "relevant_chunk_ids": ["  "]}])
    ok = validate_queries([{"query": "q", "relevant_chunk_ids": ["c1"]}])
    assert ok == [{"query": "q", "relevant_chunk_ids": ["c1"]}]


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

    no_labels = client.post(
        DATASETS_URL,
        json=_dataset_payload([{"query": "q", "relevant_chunk_ids": []}]),
    )
    assert no_labels.status_code == 422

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
