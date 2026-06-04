from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth_dependencies import ROLE_OPERATOR, require_min_role
from src.database.connection import get_db
from src.database.models import Aggregate, AnalysisResult, TelemetryRecord, User
from src.ml.predictor import AggregateNotFoundError, TelemetryNotFoundError
from src.services.context_builder import AggregateContextNotFoundError, build_aggregate_overview_context
from src.services.prediction_service import PredictionRunItem, run_prediction_for_aggregate


router = APIRouter()


class AggregateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    aggregate_id: int
    aircraft_id: int
    serial_number: str
    position: str | None
    model: str | None
    manufacturer: str | None
    installation_date: date | None
    total_cycles: int | None
    status: str | None
    source_unit_number: int | None
    aggregate_type: str


class TelemetryRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    telemetry_id: int
    aggregate_id: int
    cycle_number: int
    operational_setting_1: Decimal | None
    operational_setting_2: Decimal | None
    operational_setting_3: Decimal | None
    sensor_1: Decimal | None
    sensor_2: Decimal | None
    sensor_3: Decimal | None
    sensor_4: Decimal | None
    sensor_5: Decimal | None
    sensor_6: Decimal | None
    sensor_7: Decimal | None
    sensor_8: Decimal | None
    sensor_9: Decimal | None
    sensor_10: Decimal | None
    sensor_11: Decimal | None
    sensor_12: Decimal | None
    sensor_13: Decimal | None
    sensor_14: Decimal | None
    sensor_15: Decimal | None
    sensor_16: Decimal | None
    sensor_17: Decimal | None
    sensor_18: Decimal | None
    sensor_19: Decimal | None
    sensor_20: Decimal | None
    sensor_21: Decimal | None


class AircraftBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    aircraft_id: int
    tail_number: str
    model: str
    manufacturer: str | None
    aircraft_type: str | None
    status: str | None


class AggregateTelemetryOverview(BaseModel):
    telemetry_count: int
    latest_cycle_number: int | None
    latest_record: TelemetryRecordRead | None
    recent_records: list[TelemetryRecordRead]


class AggregateFailurePreview(BaseModel):
    failure_id: int
    flight_id: int | None
    flight_number: str | None
    failure_date: date
    failure_type: str
    severity: str | None
    flight_phase: str | None
    description: str | None
    status: str | None


class AggregateMaintenancePreview(BaseModel):
    maintenance_id: int
    failure_id: int | None
    maintenance_type: str
    maintenance_reason: str | None
    planned_date: date | None
    completed_date: date | None
    description: str | None
    result: str | None
    status: str | None


class AggregateRiskSummary(BaseModel):
    level: str
    summary: str
    factors: list[str]


class AnalysisResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    analysis_id: int
    aggregate_id: int
    telemetry_id: int | None
    cycle_number: int
    predicted_rul: int
    prediction_error: int | None
    rul_status: str | None
    anomaly_detected: bool
    anomaly_score: Decimal | None
    model_name: str | None
    model_version: str | None
    explanation: str | None
    created_at: datetime


class AggregatePredictionRead(BaseModel):
    saved: bool
    status: str
    analysis_id: int | None
    aggregate_id: int
    telemetry_id: int | None
    cycle_number: int
    predicted_rul: int
    prediction_error: int | None = None
    rul_status: str | None
    anomaly_detected: bool
    anomaly_score: Decimal | None
    model_name: str | None
    model_version: str | None
    explanation: str | None
    created_at: datetime | None = None


class AggregateOverview(BaseModel):
    aggregate: AggregateRead
    aircraft: AircraftBrief
    telemetry: AggregateTelemetryOverview
    failures_count: int
    maintenance_count: int
    recent_failures: list[AggregateFailurePreview]
    maintenance_events: list[AggregateMaintenancePreview]
    latest_analysis_result: AnalysisResultRead | None
    risk: AggregateRiskSummary


@router.get("", response_model=list[AggregateRead])
def list_aggregates(
    aircraft_id: int | None = None,
    aggregate_type: str | None = None,
    status: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[Aggregate]:
    query = select(Aggregate).order_by(Aggregate.aggregate_id).offset(skip).limit(limit)

    if aircraft_id is not None:
        query = query.where(Aggregate.aircraft_id == aircraft_id)
    if aggregate_type:
        query = query.where(Aggregate.aggregate_type == aggregate_type)
    if status:
        query = query.where(Aggregate.status == status)

    return list(db.scalars(query))


@router.get("/{aggregate_id}/overview", response_model=AggregateOverview)
def get_aggregate_overview(aggregate_id: int, db: Session = Depends(get_db)) -> AggregateOverview:
    try:
        context = build_aggregate_overview_context(db, aggregate_id)
    except AggregateContextNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return AggregateOverview(
        aggregate=AggregateRead.model_validate(context.aggregate),
        aircraft=AircraftBrief.model_validate(context.aircraft),
        telemetry=AggregateTelemetryOverview(
            telemetry_count=context.telemetry_count,
            latest_cycle_number=context.latest_cycle_number,
            latest_record=(
                TelemetryRecordRead.model_validate(context.latest_telemetry)
                if context.latest_telemetry
                else None
            ),
            recent_records=[
                TelemetryRecordRead.model_validate(record)
                for record in context.recent_telemetry_records
            ],
        ),
        failures_count=context.failures_count,
        maintenance_count=context.maintenance_count,
        recent_failures=[
            AggregateFailurePreview(
                failure_id=item.failure.failure_id,
                flight_id=item.failure.flight_id,
                flight_number=item.flight_number,
                failure_date=item.failure.failure_date,
                failure_type=item.failure.failure_type,
                severity=item.failure.severity,
                flight_phase=item.failure.flight_phase,
                description=item.failure.description,
                status=item.failure.status,
            )
            for item in context.recent_failures
        ],
        maintenance_events=[
            AggregateMaintenancePreview(
                maintenance_id=maintenance.maintenance_id,
                failure_id=maintenance.failure_id,
                maintenance_type=maintenance.maintenance_type,
                maintenance_reason=maintenance.maintenance_reason,
                planned_date=maintenance.planned_date,
                completed_date=maintenance.completed_date,
                description=maintenance.description,
                result=maintenance.result,
                status=maintenance.status,
            )
            for maintenance in context.maintenance_events
        ],
        latest_analysis_result=(
            AnalysisResultRead.model_validate(context.latest_analysis_result)
            if context.latest_analysis_result
            else None
        ),
        risk=AggregateRiskSummary(
            level=context.risk.level,
            summary=context.risk.summary,
            factors=context.risk.factors,
        ),
    )


@router.get("/{aggregate_id}/prediction", response_model=AggregatePredictionRead)
def preview_aggregate_prediction(aggregate_id: int, db: Session = Depends(get_db)) -> AggregatePredictionRead:
    try:
        run_item = run_prediction_for_aggregate(db, aggregate_id, save=False)
    except AggregateNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TelemetryNotFoundError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if run_item.prediction is None:
        raise HTTPException(status_code=500, detail="Prediction was not calculated")
    return _prediction_run_item_to_read(run_item, saved=False)


@router.post("/{aggregate_id}/prediction", response_model=AggregatePredictionRead)
def save_aggregate_prediction(
    aggregate_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> AggregatePredictionRead:
    try:
        run_item = run_prediction_for_aggregate(db, aggregate_id, save=True)
    except AggregateNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TelemetryNotFoundError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    db.commit()
    analysis_result = run_item.analysis_result
    if analysis_result is None:
        raise HTTPException(status_code=500, detail="Prediction was not saved")
    db.refresh(analysis_result)
    return _prediction_run_item_to_read(run_item, saved=True)


@router.get("/{aggregate_id}/analysis-results", response_model=list[AnalysisResultRead])
def list_aggregate_analysis_results(
    aggregate_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[AnalysisResult]:
    aggregate = db.get(Aggregate, aggregate_id)
    if aggregate is None:
        raise HTTPException(status_code=404, detail="Aggregate not found")

    query = (
        select(AnalysisResult)
        .where(AnalysisResult.aggregate_id == aggregate_id)
        .order_by(AnalysisResult.created_at.desc(), AnalysisResult.analysis_id.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(query))


@router.get("/{aggregate_id}", response_model=AggregateRead)
def get_aggregate(aggregate_id: int, db: Session = Depends(get_db)) -> Aggregate:
    aggregate = db.get(Aggregate, aggregate_id)
    if aggregate is None:
        raise HTTPException(status_code=404, detail="Aggregate not found")
    return aggregate


@router.get("/{aggregate_id}/telemetry", response_model=list[TelemetryRecordRead])
def list_aggregate_telemetry(
    aggregate_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[TelemetryRecord]:
    aggregate = db.get(Aggregate, aggregate_id)
    if aggregate is None:
        raise HTTPException(status_code=404, detail="Aggregate not found")

    query = (
        select(TelemetryRecord)
        .where(TelemetryRecord.aggregate_id == aggregate_id)
        .order_by(TelemetryRecord.cycle_number)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(query))


def _prediction_run_item_to_read(run_item: PredictionRunItem, *, saved: bool) -> AggregatePredictionRead:
    if run_item.analysis_result is not None:
        analysis = run_item.analysis_result
        return AggregatePredictionRead(
            saved=saved,
            status=run_item.status,
            analysis_id=analysis.analysis_id,
            aggregate_id=analysis.aggregate_id,
            telemetry_id=analysis.telemetry_id,
            cycle_number=analysis.cycle_number,
            predicted_rul=analysis.predicted_rul,
            prediction_error=analysis.prediction_error,
            rul_status=analysis.rul_status,
            anomaly_detected=analysis.anomaly_detected,
            anomaly_score=analysis.anomaly_score,
            model_name=analysis.model_name,
            model_version=analysis.model_version,
            explanation=analysis.explanation,
            created_at=analysis.created_at,
        )

    if run_item.prediction is None:
        raise HTTPException(status_code=500, detail="Prediction result is empty")

    prediction = run_item.prediction
    return AggregatePredictionRead(
        saved=saved,
        status=run_item.status,
        analysis_id=None,
        aggregate_id=prediction.aggregate_id,
        telemetry_id=prediction.telemetry_id,
        cycle_number=prediction.cycle_number,
        predicted_rul=prediction.predicted_rul,
        prediction_error=None,
        rul_status=prediction.rul_status,
        anomaly_detected=prediction.anomaly_detected,
        anomaly_score=prediction.anomaly_score,
        model_name=prediction.model_name,
        model_version=prediction.model_version,
        explanation=prediction.explanation,
        created_at=None,
    )
