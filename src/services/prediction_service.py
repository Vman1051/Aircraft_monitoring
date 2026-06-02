from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from src.database.models import Aggregate, AnalysisResult, TelemetryRecord
from src.ml.predictor import (
    RECENT_WINDOW_SIZE,
    BaselinePrediction,
    TelemetryNotFoundError,
    get_active_model_identity,
    predict_aggregate_rul,
    predict_aggregate_rul_at_record,
)


@dataclass(frozen=True)
class PredictionRunItem:
    aggregate_id: int
    status: str
    analysis_result: AnalysisResult | None = None
    prediction: BaselinePrediction | None = None
    reason: str | None = None


@dataclass(frozen=True)
class PredictionBatchRun:
    saved: bool
    requested_count: int
    processed_count: int
    saved_count: int
    skipped_count: int
    items: list[PredictionRunItem]


@dataclass(frozen=True)
class PredictionHistoryBackfillItem:
    aggregate_id: int
    status: str
    selected_points_count: int = 0
    new_points_count: int = 0
    existing_points_count: int = 0
    saved_count: int = 0
    reason: str | None = None


@dataclass(frozen=True)
class PredictionHistoryBackfillRun:
    dry_run: bool
    requested_count: int
    processed_count: int
    selected_points_count: int
    new_points_count: int
    existing_points_count: int
    saved_count: int
    skipped_count: int
    step: int
    items: list[PredictionHistoryBackfillItem]


@dataclass(frozen=True)
class PredictionErrorBackfillItem:
    analysis_id: int
    status: str
    target_rul: int | None = None
    previous_error: int | None = None
    prediction_error: int | None = None
    reason: str | None = None


@dataclass(frozen=True)
class PredictionErrorBackfillRun:
    dry_run: bool
    requested_count: int
    processed_count: int
    changed_count: int
    updated_count: int
    unchanged_count: int
    skipped_count: int
    items: list[PredictionErrorBackfillItem]


def run_prediction_for_aggregate(
    db: Session,
    aggregate_id: int,
    *,
    save: bool,
) -> PredictionRunItem:
    prediction = predict_aggregate_rul(db, aggregate_id)

    if not save:
        return PredictionRunItem(
            aggregate_id=aggregate_id,
            status="predicted",
            prediction=prediction,
        )

    existing_analysis_result = _get_existing_analysis_result_for_prediction(db, prediction)
    if existing_analysis_result is not None:
        return PredictionRunItem(
            aggregate_id=aggregate_id,
            status="existing",
            analysis_result=existing_analysis_result,
            prediction=prediction,
        )

    analysis_result = create_analysis_result_from_prediction(
        prediction,
        prediction_error=calculate_prediction_error(db, prediction),
    )
    db.add(analysis_result)
    db.flush()
    db.refresh(analysis_result)
    return PredictionRunItem(
        aggregate_id=aggregate_id,
        status="saved",
        analysis_result=analysis_result,
        prediction=prediction,
    )


def run_batch_predictions(
    db: Session,
    *,
    save: bool,
    limit: int | None = None,
) -> PredictionBatchRun:
    aggregate_ids = list(
        db.scalars(
            select(Aggregate.aggregate_id)
            .where(Aggregate.source_unit_number.is_not(None))
            .order_by(Aggregate.aggregate_id)
            .limit(limit)
        )
    )

    items: list[PredictionRunItem] = []
    for aggregate_id in aggregate_ids:
        try:
            item = run_prediction_for_aggregate(db, aggregate_id, save=save)
        except TelemetryNotFoundError as exc:
            item = PredictionRunItem(
                aggregate_id=aggregate_id,
                status="skipped",
                reason=str(exc),
            )
        items.append(item)

    if save:
        db.commit()

    saved_count = sum(1 for item in items if item.status == "saved")
    processed_count = sum(1 for item in items if item.status in {"predicted", "saved", "existing"})
    skipped_count = sum(1 for item in items if item.status == "skipped")

    return PredictionBatchRun(
        saved=save,
        requested_count=len(aggregate_ids),
        processed_count=processed_count,
        saved_count=saved_count,
        skipped_count=skipped_count,
        items=items,
    )


def backfill_prediction_history(
    db: Session,
    *,
    dry_run: bool,
    step: int = 20,
    limit: int | None = None,
) -> PredictionHistoryBackfillRun:
    aggregate_ids = list(
        db.scalars(
            select(Aggregate.aggregate_id)
            .where(Aggregate.source_unit_number.is_not(None))
            .order_by(Aggregate.aggregate_id)
            .limit(limit)
        )
    )

    items: list[PredictionHistoryBackfillItem] = []
    for aggregate_id in aggregate_ids:
        item = _backfill_aggregate_prediction_history(db, aggregate_id, dry_run=dry_run, step=step)
        items.append(item)

    if not dry_run:
        db.commit()

    return PredictionHistoryBackfillRun(
        dry_run=dry_run,
        requested_count=len(aggregate_ids),
        processed_count=sum(1 for item in items if item.status in {"planned", "saved"}),
        selected_points_count=sum(item.selected_points_count for item in items),
        new_points_count=sum(item.new_points_count for item in items),
        existing_points_count=sum(item.existing_points_count for item in items),
        saved_count=0 if dry_run else sum(item.saved_count for item in items),
        skipped_count=sum(1 for item in items if item.status == "skipped"),
        step=step,
        items=items,
    )


def create_analysis_result_from_prediction(
    prediction: BaselinePrediction,
    *,
    prediction_error: int | None = None,
) -> AnalysisResult:
    return AnalysisResult(
        aggregate_id=prediction.aggregate_id,
        telemetry_id=prediction.telemetry_id,
        cycle_number=prediction.cycle_number,
        predicted_rul=prediction.predicted_rul,
        prediction_error=prediction_error,
        rul_status=prediction.rul_status,
        anomaly_detected=prediction.anomaly_detected,
        anomaly_score=prediction.anomaly_score,
        model_name=prediction.model_name,
        model_version=prediction.model_version,
        explanation=prediction.explanation,
    )


def prediction_to_dict(prediction: BaselinePrediction) -> dict[str, int | bool | str | Decimal]:
    return {
        "aggregate_id": prediction.aggregate_id,
        "telemetry_id": prediction.telemetry_id,
        "cycle_number": prediction.cycle_number,
        "predicted_rul": prediction.predicted_rul,
        "rul_status": prediction.rul_status,
        "anomaly_detected": prediction.anomaly_detected,
        "anomaly_score": prediction.anomaly_score,
        "model_name": prediction.model_name,
        "model_version": prediction.model_version,
        "explanation": prediction.explanation,
    }


def calculate_prediction_error(db: Session, prediction: BaselinePrediction) -> int | None:
    target_rul = calculate_training_target_rul(
        db,
        aggregate_id=prediction.aggregate_id,
        cycle_number=prediction.cycle_number,
    )
    if target_rul is None:
        return None
    return prediction.predicted_rul - target_rul


def calculate_training_target_rul(
    db: Session,
    *,
    aggregate_id: int,
    cycle_number: int,
) -> int | None:
    max_cycle = db.scalar(
        select(func.max(TelemetryRecord.cycle_number))
        .where(TelemetryRecord.aggregate_id == aggregate_id)
    )
    if max_cycle is None or max_cycle < cycle_number:
        return None
    return int(max_cycle - cycle_number)


def backfill_prediction_errors(
    db: Session,
    *,
    dry_run: bool,
    limit: int | None = None,
) -> PredictionErrorBackfillRun:
    query = (
        select(AnalysisResult)
        .where(AnalysisResult.telemetry_id.is_not(None))
        .order_by(AnalysisResult.analysis_id)
    )
    if limit is not None:
        query = query.limit(limit)

    analysis_results = list(db.scalars(query))
    items: list[PredictionErrorBackfillItem] = []

    for analysis_result in analysis_results:
        target_rul = calculate_training_target_rul(
            db,
            aggregate_id=analysis_result.aggregate_id,
            cycle_number=analysis_result.cycle_number,
        )
        if target_rul is None:
            items.append(
                PredictionErrorBackfillItem(
                    analysis_id=analysis_result.analysis_id,
                    status="skipped",
                    previous_error=analysis_result.prediction_error,
                    reason="Target RUL cannot be calculated for this telemetry record",
                )
            )
            continue

        previous_error = analysis_result.prediction_error
        prediction_error = analysis_result.predicted_rul - target_rul
        if previous_error == prediction_error:
            items.append(
                PredictionErrorBackfillItem(
                    analysis_id=analysis_result.analysis_id,
                    status="unchanged",
                    target_rul=target_rul,
                    previous_error=previous_error,
                    prediction_error=prediction_error,
                )
            )
            continue

        if not dry_run:
            analysis_result.prediction_error = prediction_error

        items.append(
            PredictionErrorBackfillItem(
                analysis_id=analysis_result.analysis_id,
                status="planned" if dry_run else "updated",
                target_rul=target_rul,
                previous_error=previous_error,
                prediction_error=prediction_error,
            )
        )

    if not dry_run:
        db.commit()

    return PredictionErrorBackfillRun(
        dry_run=dry_run,
        requested_count=len(analysis_results),
        processed_count=sum(1 for item in items if item.status in {"planned", "updated", "unchanged"}),
        changed_count=sum(1 for item in items if item.status in {"planned", "updated"}),
        updated_count=0 if dry_run else sum(1 for item in items if item.status == "updated"),
        unchanged_count=sum(1 for item in items if item.status == "unchanged"),
        skipped_count=sum(1 for item in items if item.status == "skipped"),
        items=items,
    )


def _backfill_aggregate_prediction_history(
    db: Session,
    aggregate_id: int,
    *,
    dry_run: bool,
    step: int,
) -> PredictionHistoryBackfillItem:
    aggregate = db.get(Aggregate, aggregate_id)
    if aggregate is None:
        return PredictionHistoryBackfillItem(
            aggregate_id=aggregate_id,
            status="skipped",
            reason="Aggregate not found",
        )

    telemetry_records = list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.aggregate_id == aggregate_id)
            .order_by(TelemetryRecord.cycle_number, TelemetryRecord.telemetry_id)
        )
    )
    if not telemetry_records:
        return PredictionHistoryBackfillItem(
            aggregate_id=aggregate_id,
            status="skipped",
            reason="Telemetry records not found for aggregate",
    )

    selected_records = _select_history_records(telemetry_records, step=step)
    new_points_count = 0
    existing_points_count = 0
    saved_count = 0

    for selected_record in selected_records:
        if _analysis_result_exists(db, selected_record.telemetry_id):
            existing_points_count += 1
            continue

        if dry_run:
            new_points_count += 1
            continue

        previous_records = _previous_records_for_prediction(telemetry_records, selected_record)
        prediction = predict_aggregate_rul_at_record(
            aggregate=aggregate,
            latest_record=selected_record,
            previous_records=previous_records,
        )
        db.add(
            create_analysis_result_from_prediction(
                prediction,
                prediction_error=calculate_prediction_error(db, prediction),
            )
        )
        new_points_count += 1
        saved_count += 1

    return PredictionHistoryBackfillItem(
        aggregate_id=aggregate_id,
        status="planned" if dry_run else "saved",
        selected_points_count=len(selected_records),
        new_points_count=new_points_count,
        existing_points_count=existing_points_count,
        saved_count=saved_count,
    )


def _select_history_records(records: list[TelemetryRecord], *, step: int) -> list[TelemetryRecord]:
    selected: list[TelemetryRecord] = []
    seen_telemetry_ids: set[int] = set()

    for record in records:
        if record.cycle_number == 1 or record.cycle_number % step == 0:
            selected.append(record)
            seen_telemetry_ids.add(record.telemetry_id)

    latest_record = records[-1]
    if latest_record.telemetry_id not in seen_telemetry_ids:
        selected.append(latest_record)

    return selected


def _previous_records_for_prediction(
    records: list[TelemetryRecord],
    selected_record: TelemetryRecord,
) -> list[TelemetryRecord]:
    previous_records = [
        record
        for record in records
        if (
            record.cycle_number < selected_record.cycle_number
            or (
                record.cycle_number == selected_record.cycle_number
                and record.telemetry_id < selected_record.telemetry_id
            )
        )
    ]
    return list(reversed(previous_records[-RECENT_WINDOW_SIZE:]))


def _analysis_result_exists(db: Session, telemetry_id: int) -> bool:
    model_name, model_version = get_active_model_identity()
    return _get_existing_analysis_result(
        db,
        telemetry_id=telemetry_id,
        model_name=model_name,
        model_version=model_version,
    ) is not None


def _get_existing_analysis_result_for_prediction(
    db: Session,
    prediction: BaselinePrediction,
) -> AnalysisResult | None:
    return _get_existing_analysis_result(
        db,
        telemetry_id=prediction.telemetry_id,
        model_name=prediction.model_name,
        model_version=prediction.model_version,
    )


def _get_existing_analysis_result(
    db: Session,
    *,
    telemetry_id: int,
    model_name: str,
    model_version: str,
) -> AnalysisResult | None:
    return db.scalar(
        select(AnalysisResult)
        .where(
            and_(
                AnalysisResult.telemetry_id == telemetry_id,
                AnalysisResult.model_name == model_name,
                AnalysisResult.model_version == model_version,
            )
        )
        .order_by(AnalysisResult.created_at.desc(), AnalysisResult.analysis_id.desc())
        .limit(1)
    )
