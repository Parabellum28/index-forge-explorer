from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.schemas.evaluation import (
    EvaluationDatasetCreate,
    EvaluationDatasetSummary,
    EvaluationQueryResult,
    EvaluationRunRequest,
    EvaluationRunResponse,
    StrategyMetrics,
    StrategyQueryResult,
)
from app.services.evaluation import (
    EvaluationError,
    create_dataset,
    list_datasets,
    list_results,
    run_evaluation,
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
        created_at=report["created_at"],
    )
