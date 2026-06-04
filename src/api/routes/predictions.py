from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.api.auth_dependencies import ROLE_ADMIN, require_role
from src.database.connection import get_db
from src.database.models import User
from src.ml.degradation_forecaster import DegradationTrainingResult, train_fd001_degradation_model
from src.ml.trainer import TrainingResult, train_fd001_model
from src.services.prediction_service import (
    PredictionErrorBackfillItem,
    PredictionHistoryBackfillItem,
    PredictionRunItem,
    backfill_prediction_errors,
    backfill_prediction_history,
    run_batch_predictions,
)


router = APIRouter()


class PredictionRunItemRead(BaseModel):
    aggregate_id: int
    status: str
    reason: str | None
    analysis_id: int | None
    telemetry_id: int | None
    cycle_number: int | None
    predicted_rul: int | None
    prediction_error: int | None
    rul_status: str | None
    anomaly_detected: bool | None
    anomaly_score: Decimal | None
    model_name: str | None
    model_version: str | None
    created_at: datetime | None


class PredictionBatchRunRead(BaseModel):
    saved: bool
    requested_count: int
    processed_count: int
    saved_count: int
    skipped_count: int
    items: list[PredictionRunItemRead]


class PredictionHistoryBackfillItemRead(BaseModel):
    aggregate_id: int
    status: str
    selected_points_count: int
    new_points_count: int
    existing_points_count: int
    saved_count: int
    reason: str | None


class PredictionHistoryBackfillRunRead(BaseModel):
    dry_run: bool
    requested_count: int
    processed_count: int
    selected_points_count: int
    new_points_count: int
    existing_points_count: int
    saved_count: int
    skipped_count: int
    step: int
    items: list[PredictionHistoryBackfillItemRead]


class PredictionErrorBackfillItemRead(BaseModel):
    analysis_id: int
    status: str
    target_rul: int | None
    previous_error: int | None
    prediction_error: int | None
    reason: str | None


class PredictionErrorBackfillRunRead(BaseModel):
    dry_run: bool
    requested_count: int
    processed_count: int
    changed_count: int
    updated_count: int
    unchanged_count: int
    skipped_count: int
    items: list[PredictionErrorBackfillItemRead]


class PredictionTrainingRunRead(BaseModel):
    model_name: str
    model_version: str
    artifact_path: str
    training_rows: int
    test_rows: int
    train_aggregates_count: int
    test_aggregates_count: int
    mae: float
    rmse: float
    r2: float
    trained_at: datetime


@router.post("/train-fd001", response_model=PredictionTrainingRunRead)
def train_fd001_prediction_model(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(ROLE_ADMIN)),
) -> PredictionTrainingRunRead:
    result = train_fd001_model(db)
    return _training_result_to_read(result)


@router.post("/train-fd001-degradation", response_model=PredictionTrainingRunRead)
def train_fd001_degradation_prediction_model(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(ROLE_ADMIN)),
) -> PredictionTrainingRunRead:
    result = train_fd001_degradation_model(db)
    return _training_result_to_read(result)


@router.post("/run-batch", response_model=PredictionBatchRunRead)
def run_prediction_batch(
    save: bool = Query(default=False),
    limit: int | None = Query(default=None, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(ROLE_ADMIN)),
) -> PredictionBatchRunRead:
    batch = run_batch_predictions(db, save=save, limit=limit)
    return PredictionBatchRunRead(
        saved=batch.saved,
        requested_count=batch.requested_count,
        processed_count=batch.processed_count,
        saved_count=batch.saved_count,
        skipped_count=batch.skipped_count,
        items=[_prediction_run_item_to_read(item) for item in batch.items],
    )


@router.post("/backfill-errors", response_model=PredictionErrorBackfillRunRead)
def backfill_prediction_errors_endpoint(
    dry_run: bool = Query(default=True),
    limit: int | None = Query(default=None, ge=1, le=5000),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(ROLE_ADMIN)),
) -> PredictionErrorBackfillRunRead:
    backfill = backfill_prediction_errors(db, dry_run=dry_run, limit=limit)
    return PredictionErrorBackfillRunRead(
        dry_run=backfill.dry_run,
        requested_count=backfill.requested_count,
        processed_count=backfill.processed_count,
        changed_count=backfill.changed_count,
        updated_count=backfill.updated_count,
        unchanged_count=backfill.unchanged_count,
        skipped_count=backfill.skipped_count,
        items=[_error_backfill_item_to_read(item) for item in backfill.items],
    )


@router.post("/backfill-history", response_model=PredictionHistoryBackfillRunRead)
def backfill_prediction_history_endpoint(
    dry_run: bool = Query(default=True),
    step: int = Query(default=20, ge=5, le=100),
    limit: int | None = Query(default=None, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_role(ROLE_ADMIN)),
) -> PredictionHistoryBackfillRunRead:
    backfill = backfill_prediction_history(db, dry_run=dry_run, step=step, limit=limit)
    return PredictionHistoryBackfillRunRead(
        dry_run=backfill.dry_run,
        requested_count=backfill.requested_count,
        processed_count=backfill.processed_count,
        selected_points_count=backfill.selected_points_count,
        new_points_count=backfill.new_points_count,
        existing_points_count=backfill.existing_points_count,
        saved_count=backfill.saved_count,
        skipped_count=backfill.skipped_count,
        step=backfill.step,
        items=[_history_backfill_item_to_read(item) for item in backfill.items],
    )


def _prediction_run_item_to_read(item: PredictionRunItem) -> PredictionRunItemRead:
    if item.analysis_result is not None:
        analysis = item.analysis_result
        return PredictionRunItemRead(
            aggregate_id=item.aggregate_id,
            status=item.status,
            reason=item.reason,
            analysis_id=analysis.analysis_id,
            telemetry_id=analysis.telemetry_id,
            cycle_number=analysis.cycle_number,
            predicted_rul=analysis.predicted_rul,
            prediction_error=analysis.prediction_error,
            rul_status=analysis.rul_status,
            anomaly_detected=analysis.anomaly_detected,
            anomaly_score=analysis.anomaly_score,
            model_name=analysis.model_name,
            model_version=analysis.model_version,
            created_at=analysis.created_at,
        )

    if item.prediction is not None:
        prediction = item.prediction
        return PredictionRunItemRead(
            aggregate_id=item.aggregate_id,
            status=item.status,
            reason=item.reason,
            analysis_id=None,
            telemetry_id=prediction.telemetry_id,
            cycle_number=prediction.cycle_number,
            predicted_rul=prediction.predicted_rul,
            prediction_error=None,
            rul_status=prediction.rul_status,
            anomaly_detected=prediction.anomaly_detected,
            anomaly_score=prediction.anomaly_score,
            model_name=prediction.model_name,
            model_version=prediction.model_version,
            created_at=None,
        )

    return PredictionRunItemRead(
        aggregate_id=item.aggregate_id,
        status=item.status,
        reason=item.reason,
        analysis_id=None,
        telemetry_id=None,
        cycle_number=None,
        predicted_rul=None,
        prediction_error=None,
        rul_status=None,
        anomaly_detected=None,
        anomaly_score=None,
        model_name=None,
        model_version=None,
        created_at=None,
    )


def _history_backfill_item_to_read(
    item: PredictionHistoryBackfillItem,
) -> PredictionHistoryBackfillItemRead:
    return PredictionHistoryBackfillItemRead(
        aggregate_id=item.aggregate_id,
        status=item.status,
        selected_points_count=item.selected_points_count,
        new_points_count=item.new_points_count,
        existing_points_count=item.existing_points_count,
        saved_count=item.saved_count,
        reason=item.reason,
    )


def _error_backfill_item_to_read(
    item: PredictionErrorBackfillItem,
) -> PredictionErrorBackfillItemRead:
    return PredictionErrorBackfillItemRead(
        analysis_id=item.analysis_id,
        status=item.status,
        target_rul=item.target_rul,
        previous_error=item.previous_error,
        prediction_error=item.prediction_error,
        reason=item.reason,
    )


def _training_result_to_read(result: TrainingResult | DegradationTrainingResult) -> PredictionTrainingRunRead:
    return PredictionTrainingRunRead(
        model_name=result.model_name,
        model_version=result.model_version,
        artifact_path=str(result.artifact_path),
        training_rows=result.training_rows,
        test_rows=result.test_rows,
        train_aggregates_count=result.train_aggregates_count,
        test_aggregates_count=result.test_aggregates_count,
        mae=result.mae,
        rmse=result.rmse,
        r2=result.r2,
        trained_at=result.trained_at,
    )
