"""Evaluation lab: labelled datasets and retrieval metrics.

Metrics (per query, per strategy):
- Precision@K = relevant retrieved chunks / K
- Recall@K    = relevant retrieved chunks / total relevant chunks
- MRR         = reciprocal rank of the first relevant retrieved chunk (0 if none)

Aggregates are means across queries. Datasets and run results persist under
<data_dir>/evaluations/.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.config import Settings
from app.services import storage
from app.services.hybrid import hybrid_search
from app.services.reranking import rerank_candidates
from app.services.bm25 import search_keywords
from app.services.hybrid import semantic_matches

STRATEGIES = ("semantic", "bm25", "hybrid", "hybrid_rerank")


class EvaluationError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def evaluations_dir(settings: Settings) -> Path:
    path = storage.data_root(settings) / "evaluations"
    path.mkdir(parents=True, exist_ok=True)
    return path


def datasets_dir(settings: Settings) -> Path:
    path = evaluations_dir(settings) / "datasets"
    path.mkdir(parents=True, exist_ok=True)
    return path


def results_dir(settings: Settings) -> Path:
    path = evaluations_dir(settings) / "results"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_queries(queries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate and normalize labelled queries. Raises EvaluationError."""
    if not queries:
        raise EvaluationError("Dataset must contain at least one query.", status_code=400)
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(queries):
        query = str(item.get("query") or "").strip()
        if not query:
            raise EvaluationError(
                f"Query at position {index + 1} is empty.", status_code=400
            )
        relevant = item.get("relevant_chunk_ids")
        if relevant is None:
            relevant = []
        if not isinstance(relevant, list):
            raise EvaluationError(
                f"Query '{query}' has invalid relevant chunk labels.", status_code=400
            )
        chunk_ids = [str(chunk_id) for chunk_id in relevant]
        if any(not chunk_id.strip() for chunk_id in chunk_ids):
            raise EvaluationError(
                f"Query '{query}' contains an empty chunk id label.", status_code=400
            )
        normalized.append({"query": query, "relevant_chunk_ids": chunk_ids})
    return normalized


def create_dataset(
    name: str,
    queries: list[dict[str, Any]],
    settings: Settings,
) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise EvaluationError("Dataset name is required.", status_code=400)
    normalized = validate_queries(queries)
    dataset = {
        "id": str(uuid4()),
        "name": clean_name,
        "queries": normalized,
        "created_at": _now(),
    }
    path = datasets_dir(settings) / f"{dataset['id']}.json"
    path.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    return dataset


def list_datasets(settings: Settings) -> list[dict[str, Any]]:
    directory = datasets_dir(settings)
    datasets: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json")):
        try:
            dataset = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        datasets.append(
            {
                "id": dataset.get("id"),
                "name": dataset.get("name"),
                "query_count": len(dataset.get("queries") or []),
                "created_at": dataset.get("created_at"),
            }
        )
    return datasets


def load_dataset(settings: Settings, dataset_id: str) -> dict[str, Any]:
    path = datasets_dir(settings) / f"{dataset_id}.json"
    if not path.exists():
        raise EvaluationError("Evaluation dataset not found.", status_code=404)
    try:
        dataset = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EvaluationError("Evaluation dataset is corrupted.", status_code=500) from exc
    queries = validate_queries(dataset.get("queries") or [])
    dataset["queries"] = queries
    return dataset


def delete_dataset(dataset_id: str, settings: Settings) -> None:
    path = datasets_dir(settings) / f"{dataset_id}.json"
    if not path.exists():
        raise EvaluationError("Evaluation dataset not found.", status_code=404)
    path.unlink()


def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    return len(set(retrieved[:k]) & relevant) / k


def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return len(set(retrieved[:k]) & relevant) / len(relevant)


def mrr(retrieved: list[str], relevant: set[str]) -> float:
    for rank, chunk_id in enumerate(retrieved, start=1):
        if chunk_id in relevant:
            return 1.0 / rank
    return 0.0


def _retrieve(strategy: str, query: str, settings: Settings, k: int) -> list[str]:
    if strategy == "semantic":
        matches = semantic_matches(query, settings, top_k=k, document_id=None)
    elif strategy == "bm25":
        matches = search_keywords(query, settings, top_k=k)
    elif strategy == "hybrid":
        matches = hybrid_search(query, settings, top_k=k)
    elif strategy == "hybrid_rerank":
        pool = hybrid_search(
            query, settings, top_k=max(k, settings.rerank_candidate_limit)
        )
        ranked, _applied, _fallback = rerank_candidates(query, pool, settings)
        matches = ranked[:k]
    else:
        raise EvaluationError(f"Unknown retrieval strategy: {strategy}", status_code=400)
    return [match["chunk_id"] for match in matches]


def iter_indexed_chunks(settings: Settings) -> list[Any]:
    """Return every persisted chunk record — the canonical ID source for evaluation."""
    chunks: list[Any] = []
    for document in storage.list_document_records(settings):
        chunks.extend(storage.load_chunk_records(settings, document.id) or [])
    return chunks


def indexed_chunk_ids(settings: Settings) -> set[str]:
    return {chunk.id for chunk in iter_indexed_chunks(settings)}


def resolve_labels(
    labels: list[str], indexed_ids: set[str]
) -> tuple[list[str], list[str], list[str]]:
    """Resolve ground-truth labels to canonical full chunk IDs.

    Exact matches are kept. A label that is a unique prefix of exactly one
    indexed chunk ID (e.g. a truncated display ID) is resolved to that ID.
    Returns (resolved_ids, missing_labels, warnings).
    """
    resolved: list[str] = []
    missing: list[str] = []
    warnings: list[str] = []
    for label in labels:
        cleaned = label.strip()
        if not cleaned:
            missing.append(label)
            warnings.append("Empty chunk id label was ignored.")
            continue
        if cleaned in indexed_ids:
            resolved.append(cleaned)
            continue
        matches = [cid for cid in indexed_ids if cid.startswith(cleaned)]
        if len(matches) == 1:
            resolved.append(matches[0])
            warnings.append(
                f"Label '{cleaned}' resolved to full chunk id '{matches[0]}'."
            )
            continue
        missing.append(cleaned)
        if len(matches) > 1:
            warnings.append(
                f"Label '{cleaned}' is ambiguous — it prefixes {len(matches)} indexed chunks."
            )
        else:
            warnings.append(
                f"Ground-truth chunk id '{cleaned}' does not exist in the current index."
            )
    # Deduplicate while preserving order.
    seen: set[str] = set()
    unique_resolved = [cid for cid in resolved if not (cid in seen or seen.add(cid))]
    return unique_resolved, missing, warnings


def list_indexed_chunks(settings: Settings) -> list[dict[str, Any]]:
    """Serialized view of all indexed chunks for ground-truth relabelling."""
    return [
        {
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "filename": chunk.filename,
            "file_type": chunk.file_type,
            "chunk_index": chunk.chunk_index,
            "total_chunks": chunk.total_chunks,
            "text": chunk.text,
        }
        for chunk in iter_indexed_chunks(settings)
    ]


def load_dataset_full(settings: Settings, dataset_id: str) -> dict[str, Any]:
    return load_dataset(settings, dataset_id)


def append_query(
    dataset_id: str,
    query: str,
    relevant_chunk_ids: list[str],
    settings: Settings,
) -> dict[str, Any]:
    """Append a query to a dataset. Duplicate question text is rejected."""
    dataset = load_dataset(settings, dataset_id)
    clean_query = query.strip()
    if not clean_query:
        raise EvaluationError("Query text is required.", status_code=400)
    existing = {
        str(item.get("query") or "").strip().lower()
        for item in dataset.get("queries") or []
    }
    if clean_query.lower() in existing:
        raise EvaluationError(
            f"Query '{clean_query}' already exists in this dataset.", status_code=409
        )
    normalized = validate_queries(
        [{"query": clean_query, "relevant_chunk_ids": list(relevant_chunk_ids or [])}]
    )
    dataset["queries"].append(normalized[0])
    dataset["updated_at"] = _now()
    path = datasets_dir(settings) / f"{dataset['id']}.json"
    path.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    return dataset


def update_dataset(
    dataset_id: str,
    name: str | None,
    queries: list[dict[str, Any]],
    settings: Settings,
) -> dict[str, Any]:
    """Rewrite a dataset's labels (used for relabelling against the live index)."""
    dataset = load_dataset(settings, dataset_id)
    normalized = validate_queries(queries)
    dataset["queries"] = normalized
    if name is not None and name.strip():
        dataset["name"] = name.strip()
    dataset["updated_at"] = _now()
    path = datasets_dir(settings) / f"{dataset['id']}.json"
    path.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    return dataset


def _query_metrics(
    retrieved: list[str], relevant_ids: list[str], k: int
) -> dict[str, float]:
    relevant = set(relevant_ids)
    return {
        "precision_at_k": precision_at_k(retrieved, relevant, k),
        "recall_at_k": recall_at_k(retrieved, relevant, k),
        "mrr": mrr(retrieved, relevant),
    }


def run_evaluation(
    dataset_id: str,
    settings: Settings,
    *,
    k: int = 5,
) -> dict[str, Any]:
    dataset = load_dataset(settings, dataset_id)
    queries = dataset["queries"]

    indexed_ids = indexed_chunk_ids(settings)
    all_warnings: list[str] = []

    per_query: list[dict[str, Any]] = []
    totals = {strategy: {"precision_at_k": 0.0, "recall_at_k": 0.0, "mrr": 0.0} for strategy in STRATEGIES}

    for item in queries:
        relevant_ids, missing_ids, label_warnings = resolve_labels(
            item["relevant_chunk_ids"], indexed_ids
        )
        for warning in label_warnings:
            all_warnings.append(f"Query '{item['query']}': {warning}")
        if not relevant_ids:
            all_warnings.append(
                f"Query '{item['query']}' has no valid relevant chunk ids in the current index; "
                "its metrics will be zero."
            )
        strategies: dict[str, Any] = {}
        for strategy in STRATEGIES:
            retrieved = _retrieve(strategy, item["query"], settings, k)
            metrics = _query_metrics(retrieved, relevant_ids, k)
            strategies[strategy] = {
                "retrieved_chunk_ids": retrieved,
                **metrics,
            }
            for key, value in metrics.items():
                totals[strategy][key] += value
        per_query.append(
            {
                "query": item["query"],
                "relevant_chunk_ids": relevant_ids,
                "missing_chunk_ids": missing_ids,
                "strategies": strategies,
            }
        )

    query_count = len(queries)
    aggregate = {
        strategy: {key: total / query_count for key, total in values.items()}
        for strategy, values in totals.items()
    }

    report = {
        "id": str(uuid4()),
        "dataset_id": dataset["id"],
        "dataset_name": dataset["name"],
        "k": k,
        "query_count": query_count,
        "strategies": list(STRATEGIES),
        "per_query": per_query,
        "aggregate": aggregate,
        "warnings": all_warnings,
        "created_at": _now(),
    }
    path = results_dir(settings) / f"{report['id']}.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def list_results(settings: Settings) -> list[dict[str, Any]]:
    directory = results_dir(settings)
    results: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json"), reverse=True):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        results.append(
            {
                "id": report.get("id"),
                "dataset_id": report.get("dataset_id"),
                "dataset_name": report.get("dataset_name"),
                "k": report.get("k"),
                "query_count": report.get("query_count"),
                "created_at": report.get("created_at"),
            }
        )
    return results
