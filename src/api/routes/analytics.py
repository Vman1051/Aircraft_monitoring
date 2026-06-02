from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import Aircraft, Aggregate, AnalysisResult, FailureEvent, Flight, MaintenanceEvent
from src.ml.degradation_forecaster import (
    DegradationChart,
    DegradationChartPoint,
    DegradationForecast,
    DegradationForecastError,
    DegradationForecastPoint,
    DegradationModelNotTrainedError,
    predict_aggregate_degradation_chart,
    predict_aggregate_degradation_forecast,
)


router = APIRouter()

ACTIVE_FAILURE_STATUSES = ("Обнаружен", "В работе")
ACTIVE_MAINTENANCE_STATUSES = ("Запланировано", "В процессе")
HIGH_ATTENTION_SEVERITIES = ("Высокая", "Критическая")
RUL_STATUS_NORMAL = "\u041d\u043e\u0440\u043c\u0430"
RUL_STATUS_WARNING = "\u0422\u0440\u0435\u0431\u0443\u0435\u0442 \u0432\u043d\u0438\u043c\u0430\u043d\u0438\u044f"
RUL_STATUS_CRITICAL = "\u041a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0439"


class CountByValue(BaseModel):
    value: str
    count: int


class AnalyticsSummary(BaseModel):
    aircraft_count: int
    aggregates_count: int
    flights_count: int
    failures_count: int
    active_failures_count: int
    maintenance_count: int
    active_maintenance_count: int
    telemetry_enabled_aggregates_count: int


class ProblemAggregate(BaseModel):
    aggregate_id: int
    aircraft_id: int
    tail_number: str
    serial_number: str
    aggregate_type: str
    status: str | None
    failures_count: int
    active_failures_count: int
    high_severity_failures_count: int
    active_maintenance_count: int
    attention_score: int


class AircraftHealth(BaseModel):
    aircraft_id: int
    tail_number: str
    model: str
    aircraft_type: str | None
    status: str | None
    aggregates_count: int
    failures_count: int
    active_failures_count: int
    high_severity_failures_count: int
    active_maintenance_count: int
    flights_count: int
    attention_level: str


class PredictionSummary(BaseModel):
    predictions_count: int
    normal_count: int
    warning_count: int
    critical_count: int
    anomaly_count: int
    latest_prediction_at: datetime | None


class PredictionQuality(BaseModel):
    predictions_count: int
    evaluated_count: int
    mean_absolute_error: float | None
    mean_signed_error: float | None
    min_error: int | None
    max_error: int | None
    overestimated_count: int
    underestimated_count: int
    exact_count: int
    latest_evaluated_at: datetime | None


class PredictionAttentionItem(BaseModel):
    analysis_id: int
    aggregate_id: int
    tail_number: str
    serial_number: str
    aggregate_type: str
    cycle_number: int
    predicted_rul: int
    rul_status: str | None
    anomaly_detected: bool
    anomaly_score: Decimal | None
    model_name: str | None
    model_version: str | None
    created_at: datetime


class DegradationForecastPointRead(BaseModel):
    cycle_number: int
    horizon: int
    predicted_degradation_index: float


class DegradationForecastRead(BaseModel):
    aggregate_id: int
    current_cycle: int
    current_degradation_index: float
    boundary_cycle: int
    predicted_rul: int
    rul_model_name: str
    rul_model_version: str
    model_name: str
    model_version: str
    model_mae: float | None
    points: list[DegradationForecastPointRead]


class DegradationChartPointRead(BaseModel):
    cycle_number: int
    degradation_index: float


class DegradationChartRead(BaseModel):
    aggregate_id: int
    current_cycle: int
    current_degradation_index: float
    boundary_cycle: int
    predicted_rul: int
    rul_status: str
    state: str
    rul_model_name: str
    rul_model_version: str
    model_name: str
    model_version: str
    model_mae: float | None
    history_points: list[DegradationChartPointRead]
    forecast_points: list[DegradationChartPointRead]


@router.get("/summary", response_model=AnalyticsSummary)
def get_summary(db: Session = Depends(get_db)) -> AnalyticsSummary:
    return AnalyticsSummary(
        aircraft_count=_count_rows(db, Aircraft),
        aggregates_count=_count_rows(db, Aggregate),
        flights_count=_count_rows(db, Flight),
        failures_count=_count_rows(db, FailureEvent),
        active_failures_count=_count_where(
            db,
            FailureEvent,
            FailureEvent.status.in_(ACTIVE_FAILURE_STATUSES),
        ),
        maintenance_count=_count_rows(db, MaintenanceEvent),
        active_maintenance_count=_count_where(
            db,
            MaintenanceEvent,
            MaintenanceEvent.status.in_(ACTIVE_MAINTENANCE_STATUSES),
        ),
        telemetry_enabled_aggregates_count=_count_where(
            db,
            Aggregate,
            Aggregate.source_unit_number.is_not(None),
        ),
    )


@router.get("/failures/by-severity", response_model=list[CountByValue])
def get_failures_by_severity(db: Session = Depends(get_db)) -> list[CountByValue]:
    return _count_grouped(db, FailureEvent.severity)


@router.get("/failures/by-status", response_model=list[CountByValue])
def get_failures_by_status(db: Session = Depends(get_db)) -> list[CountByValue]:
    return _count_grouped(db, FailureEvent.status)


@router.get("/failures/by-flight-phase", response_model=list[CountByValue])
def get_failures_by_flight_phase(db: Session = Depends(get_db)) -> list[CountByValue]:
    return _count_grouped(db, FailureEvent.flight_phase)


@router.get("/maintenance/by-status", response_model=list[CountByValue])
def get_maintenance_by_status(db: Session = Depends(get_db)) -> list[CountByValue]:
    return _count_grouped(db, MaintenanceEvent.status)


@router.get("/aggregates/by-status", response_model=list[CountByValue])
def get_aggregates_by_status(db: Session = Depends(get_db)) -> list[CountByValue]:
    return _count_grouped(db, Aggregate.status)


@router.get("/predictions/summary", response_model=PredictionSummary)
def get_predictions_summary(db: Session = Depends(get_db)) -> PredictionSummary:
    return PredictionSummary(
        predictions_count=_count_rows(db, AnalysisResult),
        normal_count=_count_where(db, AnalysisResult, AnalysisResult.rul_status == RUL_STATUS_NORMAL),
        warning_count=_count_where(db, AnalysisResult, AnalysisResult.rul_status == RUL_STATUS_WARNING),
        critical_count=_count_where(db, AnalysisResult, AnalysisResult.rul_status == RUL_STATUS_CRITICAL),
        anomaly_count=_count_where(db, AnalysisResult, AnalysisResult.anomaly_detected.is_(True)),
        latest_prediction_at=db.scalar(select(func.max(AnalysisResult.created_at))),
    )


@router.get("/predictions/latest-summary", response_model=PredictionSummary)
def get_latest_predictions_summary(db: Session = Depends(get_db)) -> PredictionSummary:
    return PredictionSummary(
        predictions_count=_count_latest_predictions(db),
        normal_count=_count_latest_predictions_where(db, AnalysisResult.rul_status == RUL_STATUS_NORMAL),
        warning_count=_count_latest_predictions_where(db, AnalysisResult.rul_status == RUL_STATUS_WARNING),
        critical_count=_count_latest_predictions_where(db, AnalysisResult.rul_status == RUL_STATUS_CRITICAL),
        anomaly_count=_count_latest_predictions_where(db, AnalysisResult.anomaly_detected.is_(True)),
        latest_prediction_at=_latest_prediction_created_at(db),
    )


@router.get("/predictions/quality", response_model=PredictionQuality)
def get_prediction_quality(db: Session = Depends(get_db)) -> PredictionQuality:
    row = db.execute(
        select(
            func.count(AnalysisResult.analysis_id).label("predictions_count"),
            func.count(AnalysisResult.prediction_error).label("evaluated_count"),
            func.avg(func.abs(AnalysisResult.prediction_error))
            .filter(AnalysisResult.prediction_error.is_not(None))
            .label("mean_absolute_error"),
            func.avg(AnalysisResult.prediction_error)
            .filter(AnalysisResult.prediction_error.is_not(None))
            .label("mean_signed_error"),
            func.min(AnalysisResult.prediction_error).label("min_error"),
            func.max(AnalysisResult.prediction_error).label("max_error"),
            func.count(AnalysisResult.analysis_id)
            .filter(AnalysisResult.prediction_error > 0)
            .label("overestimated_count"),
            func.count(AnalysisResult.analysis_id)
            .filter(AnalysisResult.prediction_error < 0)
            .label("underestimated_count"),
            func.count(AnalysisResult.analysis_id)
            .filter(AnalysisResult.prediction_error == 0)
            .label("exact_count"),
            func.max(AnalysisResult.created_at)
            .filter(AnalysisResult.prediction_error.is_not(None))
            .label("latest_evaluated_at"),
        )
        .select_from(AnalysisResult)
    ).one()

    return PredictionQuality(
        predictions_count=row.predictions_count or 0,
        evaluated_count=row.evaluated_count or 0,
        mean_absolute_error=_to_float(row.mean_absolute_error),
        mean_signed_error=_to_float(row.mean_signed_error),
        min_error=row.min_error,
        max_error=row.max_error,
        overestimated_count=row.overestimated_count or 0,
        underestimated_count=row.underestimated_count or 0,
        exact_count=row.exact_count or 0,
        latest_evaluated_at=row.latest_evaluated_at,
    )


@router.get("/predictions/by-rul-status", response_model=list[CountByValue])
def get_predictions_by_rul_status(db: Session = Depends(get_db)) -> list[CountByValue]:
    return _count_grouped(db, AnalysisResult.rul_status)


@router.get("/predictions/latest-by-rul-status", response_model=list[CountByValue])
def get_latest_predictions_by_rul_status(db: Session = Depends(get_db)) -> list[CountByValue]:
    latest_analysis_ids = _latest_analysis_ids_subquery()
    rows = db.execute(
        select(AnalysisResult.rul_status, func.count())
        .join(latest_analysis_ids, AnalysisResult.analysis_id == latest_analysis_ids.c.analysis_id)
        .group_by(AnalysisResult.rul_status)
        .order_by(func.count().desc(), AnalysisResult.rul_status)
    ).all()
    return [
        CountByValue(value=value or "Не указано", count=count)
        for value, count in rows
    ]


@router.get("/predictions/latest-attention", response_model=list[PredictionAttentionItem])
@router.get("/predictions/latest-critical", response_model=list[PredictionAttentionItem])
def get_latest_attention_predictions(
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[PredictionAttentionItem]:
    latest_analysis_ids = _latest_analysis_ids_subquery()
    rows = db.execute(
        select(
            AnalysisResult,
            Aircraft.tail_number,
            Aggregate.serial_number,
            Aggregate.aggregate_type,
        )
        .join(latest_analysis_ids, AnalysisResult.analysis_id == latest_analysis_ids.c.analysis_id)
        .join(Aggregate, Aggregate.aggregate_id == AnalysisResult.aggregate_id)
        .join(Aircraft, Aircraft.aircraft_id == Aggregate.aircraft_id)
        .where(
            or_(
                AnalysisResult.rul_status.in_((RUL_STATUS_WARNING, RUL_STATUS_CRITICAL)),
                AnalysisResult.anomaly_detected.is_(True),
            )
        )
        .order_by(
            AnalysisResult.created_at.desc(),
            AnalysisResult.analysis_id.desc(),
        )
        .limit(limit)
    ).all()

    return [
        PredictionAttentionItem(
            analysis_id=analysis.analysis_id,
            aggregate_id=analysis.aggregate_id,
            tail_number=tail_number,
            serial_number=serial_number,
            aggregate_type=aggregate_type,
            cycle_number=analysis.cycle_number,
            predicted_rul=analysis.predicted_rul,
            rul_status=analysis.rul_status,
            anomaly_detected=analysis.anomaly_detected,
            anomaly_score=analysis.anomaly_score,
            model_name=analysis.model_name,
            model_version=analysis.model_version,
            created_at=analysis.created_at,
        )
        for analysis, tail_number, serial_number, aggregate_type in rows
    ]


@router.get("/aggregates/{aggregate_id}/degradation-forecast", response_model=DegradationForecastRead)
def get_aggregate_degradation_forecast(
    aggregate_id: int,
    cycle_number: int | None = Query(default=None, ge=1),
    points_count: int = Query(default=10, ge=3, le=14),
    db: Session = Depends(get_db),
) -> DegradationForecastRead:
    try:
        forecast = predict_aggregate_degradation_forecast(
            db,
            aggregate_id,
            cycle_number=cycle_number,
            points_count=points_count,
        )
    except DegradationModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DegradationForecastError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return _degradation_forecast_to_read(forecast)


@router.get("/aggregates/{aggregate_id}/degradation-chart", response_model=DegradationChartRead)
def get_aggregate_degradation_chart(
    aggregate_id: int,
    cycle_number: int | None = Query(default=None, ge=1),
    points_count: int = Query(default=14, ge=3, le=14),
    history_points_count: int = Query(default=90, ge=20, le=140),
    db: Session = Depends(get_db),
) -> DegradationChartRead:
    try:
        chart = predict_aggregate_degradation_chart(
            db,
            aggregate_id,
            cycle_number=cycle_number,
            points_count=points_count,
            history_points_count=history_points_count,
        )
    except DegradationModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DegradationForecastError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return _degradation_chart_to_read(chart)


@router.get("/problem-aggregates", response_model=list[ProblemAggregate])
def get_problem_aggregates(
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[ProblemAggregate]:
    active_failure_count = func.count(func.distinct(FailureEvent.failure_id)).filter(
        FailureEvent.status.in_(ACTIVE_FAILURE_STATUSES)
    )
    high_severity_failure_count = func.count(func.distinct(FailureEvent.failure_id)).filter(
        FailureEvent.status.in_(ACTIVE_FAILURE_STATUSES),
        FailureEvent.severity.in_(HIGH_ATTENTION_SEVERITIES)
    )
    active_maintenance_count = func.count(func.distinct(MaintenanceEvent.maintenance_id)).filter(
        MaintenanceEvent.status.in_(ACTIVE_MAINTENANCE_STATUSES)
    )
    failures_count = func.count(func.distinct(FailureEvent.failure_id))
    attention_score = (
        high_severity_failure_count * 5
        + active_failure_count * 3
        + active_maintenance_count * 2
    )

    rows = db.execute(
        select(
            Aggregate.aggregate_id,
            Aggregate.aircraft_id,
            Aircraft.tail_number,
            Aggregate.serial_number,
            Aggregate.aggregate_type,
            Aggregate.status,
            failures_count.label("failures_count"),
            active_failure_count.label("active_failures_count"),
            high_severity_failure_count.label("high_severity_failures_count"),
            active_maintenance_count.label("active_maintenance_count"),
            attention_score.label("attention_score"),
        )
        .join(Aircraft, Aircraft.aircraft_id == Aggregate.aircraft_id)
        .join(FailureEvent, FailureEvent.aggregate_id == Aggregate.aggregate_id, isouter=True)
        .join(MaintenanceEvent, MaintenanceEvent.aggregate_id == Aggregate.aggregate_id, isouter=True)
        .group_by(
            Aggregate.aggregate_id,
            Aggregate.aircraft_id,
            Aircraft.tail_number,
            Aggregate.serial_number,
            Aggregate.aggregate_type,
            Aggregate.status,
        )
        .having(attention_score > 0)
        .order_by(
            attention_score.desc(),
            high_severity_failure_count.desc(),
            active_failure_count.desc(),
            failures_count.desc(),
            Aggregate.aggregate_id,
        )
        .limit(limit)
    ).all()

    return [
        ProblemAggregate(
            aggregate_id=row.aggregate_id,
            aircraft_id=row.aircraft_id,
            tail_number=row.tail_number,
            serial_number=row.serial_number,
            aggregate_type=row.aggregate_type,
            status=row.status,
            failures_count=row.failures_count or 0,
            active_failures_count=row.active_failures_count or 0,
            high_severity_failures_count=row.high_severity_failures_count or 0,
            active_maintenance_count=row.active_maintenance_count or 0,
            attention_score=row.attention_score or 0,
        )
        for row in rows
    ]


@router.get("/aircraft-health", response_model=list[AircraftHealth])
def get_aircraft_health(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[AircraftHealth]:
    aggregates_count = func.count(func.distinct(Aggregate.aggregate_id))
    failures_count = func.count(func.distinct(FailureEvent.failure_id))
    flights_count = func.count(func.distinct(Flight.flight_id))
    active_failures_count = func.count(func.distinct(FailureEvent.failure_id)).filter(
        FailureEvent.status.in_(ACTIVE_FAILURE_STATUSES)
    )
    high_severity_failures_count = func.count(func.distinct(FailureEvent.failure_id)).filter(
        FailureEvent.status.in_(ACTIVE_FAILURE_STATUSES),
        FailureEvent.severity.in_(HIGH_ATTENTION_SEVERITIES)
    )
    active_maintenance_count = func.count(func.distinct(MaintenanceEvent.maintenance_id)).filter(
        MaintenanceEvent.status.in_(ACTIVE_MAINTENANCE_STATUSES)
    )

    rows = db.execute(
        select(
            Aircraft.aircraft_id,
            Aircraft.tail_number,
            Aircraft.model,
            Aircraft.aircraft_type,
            Aircraft.status,
            aggregates_count.label("aggregates_count"),
            failures_count.label("failures_count"),
            active_failures_count.label("active_failures_count"),
            high_severity_failures_count.label("high_severity_failures_count"),
            active_maintenance_count.label("active_maintenance_count"),
            flights_count.label("flights_count"),
        )
        .join(Aggregate, Aggregate.aircraft_id == Aircraft.aircraft_id, isouter=True)
        .join(FailureEvent, FailureEvent.aircraft_id == Aircraft.aircraft_id, isouter=True)
        .join(MaintenanceEvent, MaintenanceEvent.aircraft_id == Aircraft.aircraft_id, isouter=True)
        .join(Flight, Flight.aircraft_id == Aircraft.aircraft_id, isouter=True)
        .group_by(
            Aircraft.aircraft_id,
            Aircraft.tail_number,
            Aircraft.model,
            Aircraft.aircraft_type,
            Aircraft.status,
        )
        .order_by(active_failures_count.desc(), high_severity_failures_count.desc(), Aircraft.aircraft_id)
        .limit(limit)
    ).all()

    return [
        AircraftHealth(
            aircraft_id=row.aircraft_id,
            tail_number=row.tail_number,
            model=row.model,
            aircraft_type=row.aircraft_type,
            status=row.status,
            aggregates_count=row.aggregates_count or 0,
            failures_count=row.failures_count or 0,
            active_failures_count=row.active_failures_count or 0,
            high_severity_failures_count=row.high_severity_failures_count or 0,
            active_maintenance_count=row.active_maintenance_count or 0,
            flights_count=row.flights_count or 0,
            attention_level=_build_aircraft_attention_level(
                active_failures_count=row.active_failures_count or 0,
                high_severity_failures_count=row.high_severity_failures_count or 0,
                active_maintenance_count=row.active_maintenance_count or 0,
            ),
        )
        for row in rows
    ]


def _count_rows(db: Session, model: type) -> int:
    return db.scalar(select(func.count()).select_from(model)) or 0


def _count_where(db: Session, model: type, condition) -> int:
    return db.scalar(select(func.count()).select_from(model).where(condition)) or 0


def _count_grouped(db: Session, column) -> list[CountByValue]:
    rows = db.execute(
        select(column, func.count())
        .group_by(column)
        .order_by(func.count().desc(), column)
    ).all()
    return [
        CountByValue(value=value or "Не указано", count=count)
        for value, count in rows
    ]


def _latest_analysis_ids_subquery():
    return (
        select(func.max(AnalysisResult.analysis_id).label("analysis_id"))
        .group_by(AnalysisResult.aggregate_id)
        .subquery()
    )


def _count_latest_predictions(db: Session) -> int:
    latest_analysis_ids = _latest_analysis_ids_subquery()
    return (
        db.scalar(
            select(func.count())
            .select_from(AnalysisResult)
            .join(latest_analysis_ids, AnalysisResult.analysis_id == latest_analysis_ids.c.analysis_id)
        )
        or 0
    )


def _count_latest_predictions_where(db: Session, condition) -> int:
    latest_analysis_ids = _latest_analysis_ids_subquery()
    return (
        db.scalar(
            select(func.count())
            .select_from(AnalysisResult)
            .join(latest_analysis_ids, AnalysisResult.analysis_id == latest_analysis_ids.c.analysis_id)
            .where(condition)
        )
        or 0
    )


def _latest_prediction_created_at(db: Session) -> datetime | None:
    latest_analysis_ids = _latest_analysis_ids_subquery()
    return db.scalar(
        select(func.max(AnalysisResult.created_at))
        .select_from(AnalysisResult)
        .join(latest_analysis_ids, AnalysisResult.analysis_id == latest_analysis_ids.c.analysis_id)
    )


def _degradation_forecast_to_read(forecast: DegradationForecast) -> DegradationForecastRead:
    return DegradationForecastRead(
        aggregate_id=forecast.aggregate_id,
        current_cycle=forecast.current_cycle,
        current_degradation_index=forecast.current_degradation_index,
        boundary_cycle=forecast.boundary_cycle,
        predicted_rul=forecast.predicted_rul,
        rul_model_name=forecast.rul_model_name,
        rul_model_version=forecast.rul_model_version,
        model_name=forecast.model_name,
        model_version=forecast.model_version,
        model_mae=forecast.model_mae,
        points=[
            _degradation_forecast_point_to_read(point)
            for point in forecast.points
        ],
    )


def _degradation_forecast_point_to_read(
    point: DegradationForecastPoint,
) -> DegradationForecastPointRead:
    return DegradationForecastPointRead(
        cycle_number=point.cycle_number,
        horizon=point.horizon,
        predicted_degradation_index=point.predicted_degradation_index,
    )


def _degradation_chart_to_read(chart: DegradationChart) -> DegradationChartRead:
    return DegradationChartRead(
        aggregate_id=chart.aggregate_id,
        current_cycle=chart.current_cycle,
        current_degradation_index=chart.current_degradation_index,
        boundary_cycle=chart.boundary_cycle,
        predicted_rul=chart.predicted_rul,
        rul_status=chart.rul_status,
        state=chart.state,
        rul_model_name=chart.rul_model_name,
        rul_model_version=chart.rul_model_version,
        model_name=chart.model_name,
        model_version=chart.model_version,
        model_mae=chart.model_mae,
        history_points=[
            _degradation_chart_point_to_read(point)
            for point in chart.history_points
        ],
        forecast_points=[
            _degradation_chart_point_to_read(point)
            for point in chart.forecast_points
        ],
    )


def _degradation_chart_point_to_read(
    point: DegradationChartPoint,
) -> DegradationChartPointRead:
    return DegradationChartPointRead(
        cycle_number=point.cycle_number,
        degradation_index=point.degradation_index,
    )


def _to_float(value) -> float | None:
    if value is None:
        return None
    return float(value)


def _build_aircraft_attention_level(
    active_failures_count: int,
    high_severity_failures_count: int,
    active_maintenance_count: int,
) -> str:
    if high_severity_failures_count > 0 or active_failures_count >= 3:
        return "Высокий"
    if active_failures_count > 0 or active_maintenance_count > 0:
        return "Средний"
    return "Низкий"
