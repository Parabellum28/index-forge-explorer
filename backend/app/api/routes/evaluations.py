from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.schemas.evaluation import (
    EvaluationDatasetCreate,
    EvaluationDatasetDetail,
    EvaluationDatasetSummary,
    EvaluationDatasetUpdate,
    EvaluationQueryAppend,
    EvaluationQueryResult,
    EvaluationRunRequest,
    EvaluationRunResponse,
    IndexedChunk,
    StrategyMetrics,
    StrategyQueryResult,
)
from app.services.evaluation import (
    EvaluationError,
    append_query,
    create_dataset,
    delete_dataset,
    list_datasets,
    list_indexed_chunks,
    list_results,
    load_dataset_full,
    run_evaluation,
    update_dataset,
)

router = APIRouter(prefix="/api/v1/evaluations", tags=["evaluations"])


@router.post(
    "/datasets",
    response_model=EvaluationDatasetSummary,
    status_code=201,
    summary="Create a labelled evaluation dataset",
)
def create_evaluation_dataset(
    payload: EvaluationDatasetCreate,
    settings: Settings = Depends(get_settings),
) -> EvaluationDatasetSummary:
    try:
        dataset = create_dataset(
            payload.name,
            [query.model_dump() for query in payload.queries],
            settings,
        )
    except EvaluationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return EvaluationDatasetSummary(
        id=dataset["id"],
        name=dataset["name"],
        query_count=len(dataset["queries"]),
        created_at=dataset["created_at"],
    )


@router.get("/datasets", response_model=list[EvaluationDatasetSummary])
def list_evaluation_datasets(
    settings: Settings = Depends(get_settings),
) -> list[EvaluationDatasetSummary]:
    return [EvaluationDatasetSummary.model_validate(item) for item in list_datasets(settings)]


@router.get(
    "/datasets/{dataset_id}",
    response_model=EvaluationDatasetDetail,
    summary="Get a full evaluation dataset including query labels",
)
def get_evaluation_dataset(
    dataset_id: str,
    settings: Settings = Depends(get_settings),
) -> EvaluationDatasetDetail:
    try:
        dataset = load_dataset_full(settings, dataset_id)
    except EvaluationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return EvaluationDatasetDetail.model_validate(dataset)


@router.put(
    "/datasets/{dataset_id}",
    response_model=EvaluationDatasetDetail,
    summary="Update dataset name and ground-truth labels",
)
def update_evaluation_dataset(
    dataset_id: str,
    payload: EvaluationDatasetUpdate,
    settings: Settings = Depends(get_settings),
) -> EvaluationDatasetDetail:
    try:
        dataset = update_dataset(
            dataset_id,
            payload.name,
            [query.model_dump() for query in payload.queries],
            settings,
        )
    except EvaluationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return EvaluationDatasetDetail.model_validate(dataset)

@router.delete(
    "/datasets/{dataset_id}",
    status_code=204,
    summary="Permanently delete an evaluation dataset",
)
def delete_evaluation_dataset(
    dataset_id: str,
    settings: Settings = Depends(get_settings),
) -> None:
    try:
        delete_dataset(dataset_id, settings)
    except EvaluationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post(
    "/datasets/{dataset_id}/queries",
    response_model=EvaluationDatasetDetail,
    summary="Append a query (optionally pre-labelled) to a dataset",
)
def append_evaluation_query(
    dataset_id: str,
    payload: EvaluationQueryAppend,
    settings: Settings = Depends(get_settings),
) -> EvaluationDatasetDetail:
    try:
        dataset = append_query(
            dataset_id,
            payload.query,
            payload.relevant_chunk_ids,
            settings,
        )
    except EvaluationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return EvaluationDatasetDetail.model_validate(dataset)


@router.get(
    "/indexed-chunks",
    response_model=list[IndexedChunk],
    summary="List all currently indexed chunks for ground-truth labelling",
)
def get_indexed_chunks(
    settings: Settings = Depends(get_settings),
) -> list[IndexedChunk]:
    return [IndexedChunk.model_validate(item) for item in list_indexed_chunks(settings)]


@router.get("/results")
def list_evaluation_results(settings: Settings = Depends(get_settings)):
    return list_results(settings)


@router.post("/run", response_model=EvaluationRunResponse, summary="Run an evaluation")
def run_evaluation_endpoint(
    payload: EvaluationRunRequest,
    settings: Settings = Depends(get_settings),
) -> EvaluationRunResponse:
    try:
        report = run_evaluation(payload.dataset_id, settings, k=payload.k)
    except EvaluationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return EvaluationRunResponse(
        id=report["id"],
        dataset_id=report["dataset_id"],
        dataset_name=report["dataset_name"],
        k=report["k"],
        query_count=report["query_count"],
        strategies=report["strategies"],
        per_query=[EvaluationQueryResult.model_validate(item) for item in report["per_query"]],
        aggregate={
            strategy: StrategyMetrics.model_validate(metrics)
            for strategy, metrics in report["aggregate"].items()
        },
        warnings=report.get("warnings") or [],
        created_at=report["created_at"],
    )
