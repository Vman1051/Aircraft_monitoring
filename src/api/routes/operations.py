from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from src.api.auth_dependencies import ROLE_OPERATOR, require_min_role
from src.api.schemas.operations import (
    OperationActionExecuteRequest,
    OperationActionExecuteResponse,
    OperationAlert,
    OperationAlertDetail,
    OperationAvailableAction,
    OperationDashboard,
    OperationSummary,
    OperationTimelineEvent,
)
from src.database.connection import get_db
from src.database.models import Aircraft, Aggregate, AnalysisResult, AuditLog, FailureEvent, Flight, MaintenanceEvent, Task, User
from src.services.status_update_service import update_failure_event_status, update_maintenance_event_status
from src.services.status_workflow import (
    MAINTENANCE_STATUS_COMPLETED,
    get_failure_next_statuses,
    get_maintenance_next_statuses,
)


router = APIRouter()

ACTIVE_FAILURE_STATUSES = (
    "\u041e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d",
    "\u0412 \u0440\u0430\u0431\u043e\u0442\u0435",
)
ACTIVE_MAINTENANCE_STATUSES = (
    "\u0417\u0430\u043f\u043b\u0430\u043d\u0438\u0440\u043e\u0432\u0430\u043d\u043e",
    "\u0412 \u043f\u0440\u043e\u0446\u0435\u0441\u0441\u0435",
)
HIGH_FAILURE_SEVERITIES = (
    "\u0412\u044b\u0441\u043e\u043a\u0430\u044f",
    "\u041a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
)
RUL_STATUS_WARNING = "\u0422\u0440\u0435\u0431\u0443\u0435\u0442 \u0432\u043d\u0438\u043c\u0430\u043d\u0438\u044f"
RUL_STATUS_CRITICAL = "\u041a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0439"
AIRCRAFT_STATUS_ACTIVE = "\u0412 \u044d\u043a\u0441\u043f\u043b\u0443\u0430\u0442\u0430\u0446\u0438\u0438"

SEVERITY_CRITICAL = "critical"
SEVERITY_WARNING = "warning"
SEVERITY_INFO = "info"
SEVERITY_NORMAL = "normal"
MAX_ALERT_CANDIDATES = 500
MIN_OPERATION_ALERT_RISK_SCORE = 35
WARNING_OPERATION_ALERT_RISK_SCORE = 65
CRITICAL_OPERATION_ALERT_RISK_SCORE = 90


@router.get("/summary", response_model=OperationSummary)
def get_operation_summary(db: Session = Depends(get_db)) -> OperationSummary:
    return _build_operation_summary(db)


@router.get("/dashboard", response_model=OperationDashboard)
def get_operation_dashboard(
    alerts_limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
) -> OperationDashboard:
    alerts = list_operation_alerts(limit=alerts_limit, db=db)
    return OperationDashboard(
        summary=_build_operation_summary(db),
        alerts=alerts,
    )


@router.get("/alerts", response_model=list[OperationAlert])
def list_operation_alerts(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[OperationAlert]:
    candidate_limit = min(max(limit * 3, 50), MAX_ALERT_CANDIDATES)
    alerts = [
        *_get_prediction_alerts(db, candidate_limit),
        *_get_failure_alerts(db, candidate_limit),
        *_get_maintenance_alerts(db, candidate_limit),
    ]
    alerts.sort(key=_alert_sort_key)
    significant_alerts = _filter_significant_alerts(alerts)
    return significant_alerts[:limit]


@router.post("/actions/execute", response_model=OperationActionExecuteResponse)
def execute_operation_action(
    request: OperationActionExecuteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> OperationActionExecuteResponse:
    if request.action_type == "update_failure_status":
        return _execute_failure_status_action(db, request, current_user)
    if request.action_type == "update_maintenance_status":
        return _execute_maintenance_status_action(db, request, current_user)
    raise HTTPException(status_code=400, detail="Unsupported action_type")


@router.get("/alerts/{source_table}/{source_id}", response_model=OperationAlertDetail)
def get_operation_alert_detail(
    source_table: str,
    source_id: int,
    db: Session = Depends(get_db),
) -> OperationAlertDetail:
    return build_operation_alert_detail(db, source_table, source_id)


@router.get("/timeline", response_model=list[OperationTimelineEvent])
def list_operation_timeline(
    aircraft_id: int | None = None,
    aggregate_id: int | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[OperationTimelineEvent]:
    events = [
        *_get_flight_timeline_events(db, aircraft_id=aircraft_id, aggregate_id=aggregate_id, limit=limit),
        *_get_failure_timeline_events(db, aircraft_id=aircraft_id, aggregate_id=aggregate_id, limit=limit),
        *_get_maintenance_timeline_events(db, aircraft_id=aircraft_id, aggregate_id=aggregate_id, limit=limit),
        *_get_prediction_timeline_events(db, aircraft_id=aircraft_id, aggregate_id=aggregate_id, limit=limit),
        *_get_audit_timeline_events(db, aircraft_id=aircraft_id, aggregate_id=aggregate_id, limit=limit),
    ]
    events.sort(key=_timeline_sort_key)
    return events[:limit]


def _execute_failure_status_action(
    db: Session,
    request: OperationActionExecuteRequest,
    current_user: User,
) -> OperationActionExecuteResponse:
    failure = db.get(FailureEvent, request.source_id)
    if failure is None:
        raise HTTPException(status_code=404, detail="Failure event not found")

    try:
        update_failure_event_status(
            db,
            failure,
            status=request.target_status,
            actor_user_id=current_user.user_id,
            actor=current_user.full_name or current_user.username,
            comment=request.comment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    db.commit()
    db.refresh(failure)
    return OperationActionExecuteResponse(
        action_type=request.action_type,
        source_table="failure_events",
        source_id=failure.failure_id,
        updated_entity=_serialize_failure(failure) or {},
        alert_detail=build_operation_alert_detail(db, "failure_events", failure.failure_id),
    )


def _execute_maintenance_status_action(
    db: Session,
    request: OperationActionExecuteRequest,
    current_user: User,
) -> OperationActionExecuteResponse:
    maintenance = db.get(MaintenanceEvent, request.source_id)
    if maintenance is None:
        raise HTTPException(status_code=404, detail="Maintenance event not found")

    try:
        update_maintenance_event_status(
            db,
            maintenance,
            status=request.target_status,
            result=request.result,
            completed_date=request.completed_date,
            actor_user_id=current_user.user_id,
            actor=current_user.full_name or current_user.username,
            comment=request.comment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    db.commit()
    db.refresh(maintenance)
    return OperationActionExecuteResponse(
        action_type=request.action_type,
        source_table="maintenance_events",
        source_id=maintenance.maintenance_id,
        updated_entity=_serialize_maintenance(maintenance) or {},
        alert_detail=build_operation_alert_detail(db, "maintenance_events", maintenance.maintenance_id),
    )


def _build_operation_summary(db: Session) -> OperationSummary:
    latest_predictions_count = _count_latest_predictions(db)
    critical_prediction_count = _count_latest_predictions_where(
        db,
        _critical_prediction_condition(),
    )
    warning_prediction_count = _count_latest_predictions_where(
        db,
        _warning_prediction_condition(),
    )
    active_failures_count = _count_where(
        db,
        FailureEvent,
        FailureEvent.status.in_(ACTIVE_FAILURE_STATUSES),
    )
    high_severity_failures_count = _count_where(
        db,
        FailureEvent,
        and_(
            FailureEvent.status.in_(ACTIVE_FAILURE_STATUSES),
            FailureEvent.severity.in_(HIGH_FAILURE_SEVERITIES),
        ),
    )
    warning_failures_count = active_failures_count - high_severity_failures_count
    warning_maintenance_count = _count_where(
        db,
        MaintenanceEvent,
        and_(
            MaintenanceEvent.status.in_(ACTIVE_MAINTENANCE_STATUSES),
            MaintenanceEvent.failure_id.is_not(None),
        ),
    )
    info_maintenance_count = _count_where(
        db,
        MaintenanceEvent,
        and_(
            MaintenanceEvent.status.in_(ACTIVE_MAINTENANCE_STATUSES),
            MaintenanceEvent.failure_id.is_(None),
        ),
    )
    active_maintenance_count = warning_maintenance_count + info_maintenance_count

    critical_alerts_count = critical_prediction_count + high_severity_failures_count
    warning_alerts_count = warning_prediction_count + warning_failures_count + warning_maintenance_count
    info_alerts_count = info_maintenance_count
    total_alerts_count = critical_alerts_count + warning_alerts_count + info_alerts_count
    overall_status = _build_overall_status(critical_alerts_count, warning_alerts_count)

    return OperationSummary(
        generated_at=datetime.utcnow(),
        overall_status=overall_status,
        overall_message=_build_overall_message(overall_status),
        aircraft_count=_count_rows(db, Aircraft),
        active_aircraft_count=_count_where(db, Aircraft, Aircraft.status == AIRCRAFT_STATUS_ACTIVE),
        aggregates_count=_count_rows(db, Aggregate),
        telemetry_enabled_aggregates_count=_count_where(db, Aggregate, Aggregate.source_unit_number.is_not(None)),
        active_failures_count=active_failures_count,
        high_severity_failures_count=high_severity_failures_count,
        active_maintenance_count=active_maintenance_count,
        latest_predictions_count=latest_predictions_count,
        prediction_attention_count=critical_prediction_count + warning_prediction_count,
        critical_alerts_count=critical_alerts_count,
        warning_alerts_count=warning_alerts_count,
        info_alerts_count=info_alerts_count,
        total_alerts_count=total_alerts_count,
    )


def _get_prediction_alerts(db: Session, limit: int) -> list[OperationAlert]:
    latest_analysis_ids = _latest_analysis_ids_subquery()
    rows = db.execute(
        select(
            AnalysisResult,
            Aggregate.serial_number,
            Aggregate.position,
            Aggregate.aggregate_type,
            Aircraft.aircraft_id,
            Aircraft.tail_number,
        )
        .join(latest_analysis_ids, AnalysisResult.analysis_id == latest_analysis_ids.c.analysis_id)
        .join(Aggregate, Aggregate.aggregate_id == AnalysisResult.aggregate_id)
        .join(Aircraft, Aircraft.aircraft_id == Aggregate.aircraft_id)
        .where(
            or_(
                _critical_prediction_condition(),
                _warning_prediction_condition(),
            )
        )
        .order_by(
            _prediction_alert_priority().asc(),
            AnalysisResult.created_at.desc(),
            AnalysisResult.analysis_id.desc(),
        )
        .limit(limit)
    ).all()

    alerts = []
    for analysis, serial_number, position, aggregate_type, aircraft_id, tail_number in rows:
        severity = (
            SEVERITY_CRITICAL
            if analysis.rul_status == RUL_STATUS_CRITICAL or analysis.anomaly_detected
            else SEVERITY_WARNING
        )
        risk_score = _prediction_risk_score(analysis)
        alerts.append(
            OperationAlert(
                alert_type="critical_prediction" if severity == SEVERITY_CRITICAL else "warning_prediction",
                severity=severity,
                risk_score=risk_score,
                risk_factors=_prediction_risk_factors(analysis),
                aircraft_id=aircraft_id,
                tail_number=tail_number,
                aggregate_id=analysis.aggregate_id,
                aggregate_serial_number=serial_number,
                source_table="analysis_results",
                source_id=analysis.analysis_id,
                title=(
                    "\u041a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0439 "
                    "RUL-\u043f\u0440\u043e\u0433\u043d\u043e\u0437"
                    if severity == SEVERITY_CRITICAL
                    else "RUL-\u043f\u0440\u043e\u0433\u043d\u043e\u0437 "
                    "\u0442\u0440\u0435\u0431\u0443\u0435\u0442 "
                    "\u0432\u043d\u0438\u043c\u0430\u043d\u0438\u044f"
                ),
                description=(
                    f"{tail_number}: {aggregate_type} {serial_number} "
                    f"({position or '-'}) "
                    f"\u0438\u043c\u0435\u0435\u0442 RUL {analysis.predicted_rul} "
                    "\u0446\u0438\u043a\u043b\u043e\u0432; "
                    f"\u0441\u0442\u0430\u0442\u0443\u0441: {analysis.rul_status or '-'}, "
                    f"anomaly_score: {analysis.anomaly_score or '-'}."
                ),
                created_at=_to_iso(analysis.created_at),
                details={
                    "predicted_rul": analysis.predicted_rul,
                    "rul_status": analysis.rul_status,
                    "anomaly_detected": analysis.anomaly_detected,
                    "anomaly_score": _decimal_to_float(analysis.anomaly_score),
                    "model_name": analysis.model_name,
                    "model_version": analysis.model_version,
                },
            )
        )
    return alerts


def _get_failure_alerts(db: Session, limit: int) -> list[OperationAlert]:
    rows = db.execute(
        select(
            FailureEvent,
            Aircraft.tail_number,
            Aggregate.serial_number,
            Aggregate.aggregate_type,
        )
        .join(Aircraft, Aircraft.aircraft_id == FailureEvent.aircraft_id)
        .join(Aggregate, Aggregate.aggregate_id == FailureEvent.aggregate_id, isouter=True)
        .where(FailureEvent.status.in_(ACTIVE_FAILURE_STATUSES))
        .order_by(
            _failure_alert_priority().asc(),
            FailureEvent.failure_date.desc(),
            FailureEvent.failure_id.desc(),
        )
        .limit(limit)
    ).all()

    alerts = []
    for failure, tail_number, serial_number, aggregate_type in rows:
        latest_analysis = _get_latest_analysis_result(db, failure.aggregate_id)
        severity = (
            SEVERITY_CRITICAL
            if failure.severity in HIGH_FAILURE_SEVERITIES
            else SEVERITY_WARNING
        )
        risk_score = _failure_risk_score(failure, latest_analysis)
        alerts.append(
            OperationAlert(
                alert_type="active_failure",
                severity=severity,
                risk_score=risk_score,
                risk_factors=_failure_risk_factors(failure, latest_analysis),
                aircraft_id=failure.aircraft_id,
                tail_number=tail_number,
                aggregate_id=failure.aggregate_id,
                aggregate_serial_number=serial_number,
                source_table="failure_events",
                source_id=failure.failure_id,
                title="\u0410\u043a\u0442\u0438\u0432\u043d\u044b\u0439 \u043e\u0442\u043a\u0430\u0437",
                description=(
                    f"{tail_number}: {failure.failure_type}; "
                    f"\u0430\u0433\u0440\u0435\u0433\u0430\u0442: {serial_number or '-'} "
                    f"({aggregate_type or '-'}); "
                    f"\u0441\u0435\u0440\u044c\u0435\u0437\u043d\u043e\u0441\u0442\u044c: "
                    f"{failure.severity or '-'}; "
                    f"\u0444\u0430\u0437\u0430: {failure.flight_phase or '-'}."
                ),
                created_at=_to_iso(failure.failure_date),
                details={
                    "failure_type": failure.failure_type,
                    "failure_status": failure.status,
                    "failure_severity": failure.severity,
                    "flight_id": failure.flight_id,
                    "flight_phase": failure.flight_phase,
                },
            )
        )
    return alerts


def _get_maintenance_alerts(db: Session, limit: int) -> list[OperationAlert]:
    rows = db.execute(
        select(
            MaintenanceEvent,
            Aircraft.tail_number,
            Aggregate.serial_number,
            Aggregate.aggregate_type,
        )
        .join(Aircraft, Aircraft.aircraft_id == MaintenanceEvent.aircraft_id)
        .join(Aggregate, Aggregate.aggregate_id == MaintenanceEvent.aggregate_id, isouter=True)
        .where(MaintenanceEvent.status.in_(ACTIVE_MAINTENANCE_STATUSES))
        .order_by(
            _maintenance_alert_priority().asc(),
            MaintenanceEvent.planned_date.desc(),
            MaintenanceEvent.maintenance_id.desc(),
        )
        .limit(limit)
    ).all()

    alerts = []
    for maintenance, tail_number, serial_number, aggregate_type in rows:
        latest_analysis = _get_latest_analysis_result(db, maintenance.aggregate_id)
        severity = SEVERITY_WARNING if maintenance.failure_id else SEVERITY_INFO
        risk_score = _maintenance_risk_score(maintenance, latest_analysis)
        alerts.append(
            OperationAlert(
                alert_type="active_maintenance",
                severity=severity,
                risk_score=risk_score,
                risk_factors=_maintenance_risk_factors(maintenance, latest_analysis),
                aircraft_id=maintenance.aircraft_id,
                tail_number=tail_number,
                aggregate_id=maintenance.aggregate_id,
                aggregate_serial_number=serial_number,
                source_table="maintenance_events",
                source_id=maintenance.maintenance_id,
                title=(
                    "\u0422\u041e \u043f\u043e \u043e\u0442\u043a\u0430\u0437\u0443"
                    if maintenance.failure_id
                    else "\u0410\u043a\u0442\u0438\u0432\u043d\u043e\u0435 \u0422\u041e"
                ),
                description=(
                    f"{tail_number}: {maintenance.maintenance_type}; "
                    f"\u0430\u0433\u0440\u0435\u0433\u0430\u0442: {serial_number or '-'} "
                    f"({aggregate_type or '-'}); "
                    f"\u0441\u0442\u0430\u0442\u0443\u0441: {maintenance.status or '-'}; "
                    f"\u043f\u043b\u0430\u043d: {maintenance.planned_date or '-'}."
                ),
                created_at=_to_iso(maintenance.planned_date),
                details={
                    "maintenance_type": maintenance.maintenance_type,
                    "maintenance_status": maintenance.status,
                    "maintenance_reason": maintenance.maintenance_reason,
                    "failure_id": maintenance.failure_id,
                    "planned_date": _to_iso(maintenance.planned_date),
                    "completed_date": _to_iso(maintenance.completed_date),
                },
            )
        )
    return alerts


def _get_flight_timeline_events(
    db: Session,
    aircraft_id: int | None,
    aggregate_id: int | None,
    limit: int,
) -> list[OperationTimelineEvent]:
    if aggregate_id is not None:
        return []

    query = (
        select(Flight, Aircraft.tail_number)
        .join(Aircraft, Aircraft.aircraft_id == Flight.aircraft_id)
        .order_by(Flight.departure_time.desc(), Flight.flight_id.desc())
        .limit(limit)
    )
    if aircraft_id is not None:
        query = query.where(Flight.aircraft_id == aircraft_id)

    rows = db.execute(query).all()
    events = []
    for flight, tail_number in rows:
        route = f"{flight.departure_airport or '-'} -> {flight.arrival_airport or '-'}"
        events.append(
            OperationTimelineEvent(
                event_type="flight",
                severity=SEVERITY_INFO,
                event_date=_to_iso(flight.departure_time),
                aircraft_id=flight.aircraft_id,
                tail_number=tail_number,
                aggregate_id=None,
                aggregate_serial_number=None,
                source_table="flights",
                source_id=flight.flight_id,
                title="\u041f\u043e\u043b\u0435\u0442",
                description=f"{tail_number}: {flight.flight_number or '-'}; {route}.",
                details={
                    "flight_number": flight.flight_number,
                    "departure_airport": flight.departure_airport,
                    "arrival_airport": flight.arrival_airport,
                    "departure_time": _to_iso(flight.departure_time),
                    "arrival_time": _to_iso(flight.arrival_time),
                    "flight_hours": _decimal_to_float(flight.flight_hours),
                    "weather_conditions": flight.weather_conditions,
                    "status": flight.status,
                },
            )
        )
    return events


def _get_failure_timeline_events(
    db: Session,
    aircraft_id: int | None,
    aggregate_id: int | None,
    limit: int,
) -> list[OperationTimelineEvent]:
    query = (
        select(
            FailureEvent,
            Aircraft.tail_number,
            Aggregate.serial_number,
            Aggregate.aggregate_type,
        )
        .join(Aircraft, Aircraft.aircraft_id == FailureEvent.aircraft_id)
        .join(Aggregate, Aggregate.aggregate_id == FailureEvent.aggregate_id, isouter=True)
        .order_by(FailureEvent.failure_date.desc(), FailureEvent.failure_id.desc())
        .limit(limit)
    )
    if aircraft_id is not None:
        query = query.where(FailureEvent.aircraft_id == aircraft_id)
    if aggregate_id is not None:
        query = query.where(FailureEvent.aggregate_id == aggregate_id)

    rows = db.execute(query).all()
    events = []
    for failure, tail_number, serial_number, aggregate_type in rows:
        severity = (
            SEVERITY_CRITICAL
            if failure.severity in HIGH_FAILURE_SEVERITIES
            else SEVERITY_WARNING
        )
        events.append(
            OperationTimelineEvent(
                event_type="failure",
                severity=severity,
                event_date=_to_iso(failure.failure_date),
                aircraft_id=failure.aircraft_id,
                tail_number=tail_number,
                aggregate_id=failure.aggregate_id,
                aggregate_serial_number=serial_number,
                source_table="failure_events",
                source_id=failure.failure_id,
                title="\u041e\u0442\u043a\u0430\u0437",
                description=(
                    f"{failure.failure_type}; "
                    f"\u0441\u0442\u0430\u0442\u0443\u0441: {failure.status or '-'}."
                ),
                details={
                    "failure_type": failure.failure_type,
                    "severity": failure.severity,
                    "flight_id": failure.flight_id,
                    "flight_phase": failure.flight_phase,
                    "description": failure.description,
                    "status": failure.status,
                },
            )
        )
    return events


def _get_maintenance_timeline_events(
    db: Session,
    aircraft_id: int | None,
    aggregate_id: int | None,
    limit: int,
) -> list[OperationTimelineEvent]:
    query = (
        select(
            MaintenanceEvent,
            Aircraft.tail_number,
            Aggregate.serial_number,
            Aggregate.aggregate_type,
        )
        .join(Aircraft, Aircraft.aircraft_id == MaintenanceEvent.aircraft_id)
        .join(Aggregate, Aggregate.aggregate_id == MaintenanceEvent.aggregate_id, isouter=True)
        .order_by(MaintenanceEvent.planned_date.desc(), MaintenanceEvent.maintenance_id.desc())
        .limit(limit)
    )
    if aircraft_id is not None:
        query = query.where(MaintenanceEvent.aircraft_id == aircraft_id)
    if aggregate_id is not None:
        query = query.where(MaintenanceEvent.aggregate_id == aggregate_id)

    rows = db.execute(query).all()
    events = []
    for maintenance, tail_number, serial_number, aggregate_type in rows:
        events.append(
            OperationTimelineEvent(
                event_type="maintenance",
                severity=SEVERITY_WARNING if maintenance.failure_id else SEVERITY_INFO,
                event_date=_to_iso(maintenance.planned_date),
                aircraft_id=maintenance.aircraft_id,
                tail_number=tail_number,
                aggregate_id=maintenance.aggregate_id,
                aggregate_serial_number=serial_number,
                source_table="maintenance_events",
                source_id=maintenance.maintenance_id,
                title="\u0422\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u043e\u0431\u0441\u043b\u0443\u0436\u0438\u0432\u0430\u043d\u0438\u0435",
                description=(
                    f"{maintenance.maintenance_type}; "
                    f"\u0441\u0442\u0430\u0442\u0443\u0441: {maintenance.status or '-'}."
                ),
                details={
                    "maintenance_type": maintenance.maintenance_type,
                    "maintenance_reason": maintenance.maintenance_reason,
                    "failure_id": maintenance.failure_id,
                    "planned_date": _to_iso(maintenance.planned_date),
                    "completed_date": _to_iso(maintenance.completed_date),
                    "description": maintenance.description,
                    "result": maintenance.result,
                    "status": maintenance.status,
                },
            )
        )
    return events


def _get_prediction_timeline_events(
    db: Session,
    aircraft_id: int | None,
    aggregate_id: int | None,
    limit: int,
) -> list[OperationTimelineEvent]:
    query = (
        select(
            AnalysisResult,
            Aircraft.aircraft_id,
            Aircraft.tail_number,
            Aggregate.serial_number,
            Aggregate.aggregate_type,
        )
        .join(Aggregate, Aggregate.aggregate_id == AnalysisResult.aggregate_id)
        .join(Aircraft, Aircraft.aircraft_id == Aggregate.aircraft_id)
        .order_by(AnalysisResult.created_at.desc(), AnalysisResult.analysis_id.desc())
        .limit(limit)
    )
    if aircraft_id is not None:
        query = query.where(Aircraft.aircraft_id == aircraft_id)
    if aggregate_id is not None:
        query = query.where(AnalysisResult.aggregate_id == aggregate_id)

    rows = db.execute(query).all()
    events = []
    for analysis, aircraft_id_value, tail_number, serial_number, aggregate_type in rows:
        severity = _prediction_severity(analysis)
        events.append(
            OperationTimelineEvent(
                event_type="prediction",
                severity=severity,
                event_date=_to_iso(analysis.created_at),
                aircraft_id=aircraft_id_value,
                tail_number=tail_number,
                aggregate_id=analysis.aggregate_id,
                aggregate_serial_number=serial_number,
                source_table="analysis_results",
                source_id=analysis.analysis_id,
                title="RUL-\u0430\u043d\u0430\u043b\u0438\u0437",
                description=(
                    f"RUL {analysis.predicted_rul}; "
                    f"\u0441\u0442\u0430\u0442\u0443\u0441: {analysis.rul_status or '-'}."
                ),
                details={
                    "cycle_number": analysis.cycle_number,
                    "telemetry_id": analysis.telemetry_id,
                    "predicted_rul": analysis.predicted_rul,
                    "prediction_error": analysis.prediction_error,
                    "rul_status": analysis.rul_status,
                    "anomaly_detected": analysis.anomaly_detected,
                    "anomaly_score": _decimal_to_float(analysis.anomaly_score),
                    "model_name": analysis.model_name,
                    "model_version": analysis.model_version,
                },
            )
        )
    return events


def _get_audit_timeline_events(
    db: Session,
    aircraft_id: int | None,
    aggregate_id: int | None,
    limit: int,
) -> list[OperationTimelineEvent]:
    audit_logs = list(
        db.scalars(
            select(AuditLog)
            .order_by(AuditLog.created_at.desc(), AuditLog.audit_id.desc())
            .limit(max(limit * 5, 100))
        )
    )
    filtered_logs = [
        audit_log
        for audit_log in audit_logs
        if _audit_log_matches_context(audit_log, aircraft_id=aircraft_id, aggregate_id=aggregate_id)
    ][:limit]
    if not filtered_logs:
        return []

    aircraft_map = _get_aircraft_map(db, _audit_aircraft_ids(filtered_logs))
    aggregate_map = _get_aggregate_map(db, _audit_aggregate_ids(filtered_logs))

    events = []
    for audit_log in filtered_logs:
        details = audit_log.details or {}
        aircraft_id_value = _details_int(details, "aircraft_id")
        aggregate_id_value = _details_int(details, "aggregate_id")
        aircraft = aircraft_map.get(aircraft_id_value)
        aggregate = aggregate_map.get(aggregate_id_value)
        events.append(
            OperationTimelineEvent(
                event_type="audit_log",
                severity=SEVERITY_INFO,
                event_date=_to_iso(audit_log.created_at),
                aircraft_id=aircraft_id_value,
                tail_number=aircraft.tail_number if aircraft else None,
                aggregate_id=aggregate_id_value,
                aggregate_serial_number=aggregate.serial_number if aggregate else None,
                source_table="audit_logs",
                source_id=audit_log.audit_id,
                title=_audit_title(audit_log),
                description=_audit_description(audit_log),
                details={
                    "entity_type": audit_log.entity_type,
                    "entity_id": audit_log.entity_id,
                    "action": audit_log.action,
                    "field_name": audit_log.field_name,
                    "old_value": audit_log.old_value,
                    "new_value": audit_log.new_value,
                    "actor": audit_log.actor,
                    "comment": audit_log.comment,
                    "details": details,
                },
            )
        )
    return events


def build_operation_alert_detail(
    db: Session,
    source_table: str,
    source_id: int,
) -> OperationAlertDetail:
    if source_table == "analysis_results":
        return _build_analysis_alert_detail(db, source_id)
    if source_table == "failure_events":
        return _build_failure_alert_detail(db, source_id)
    if source_table == "maintenance_events":
        return _build_maintenance_alert_detail(db, source_id)
    if source_table == "flights":
        return _build_flight_event_detail(db, source_id)
    raise HTTPException(status_code=400, detail="Unsupported source_table")


def _build_analysis_alert_detail(db: Session, analysis_id: int) -> OperationAlertDetail:
    row = db.execute(
        select(AnalysisResult, Aggregate, Aircraft)
        .join(Aggregate, Aggregate.aggregate_id == AnalysisResult.aggregate_id)
        .join(Aircraft, Aircraft.aircraft_id == Aggregate.aircraft_id)
        .where(AnalysisResult.analysis_id == analysis_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Analysis result not found")

    analysis, aggregate, aircraft = row
    alert = _operation_alert_from_analysis(analysis, aggregate, aircraft)
    latest_analysis = _get_latest_analysis_result(db, aggregate.aggregate_id)
    return OperationAlertDetail(
        alert=alert,
        source=_serialize_analysis_result(analysis),
        aircraft=_serialize_aircraft(aircraft),
        aggregate=_serialize_aggregate(aggregate),
        flight=None,
        failure=None,
        maintenance=None,
        latest_analysis_result=_serialize_analysis_result(latest_analysis),
        related_failures=_get_related_failures(db, aggregate_id=aggregate.aggregate_id),
        related_maintenance=_get_related_maintenance(db, aggregate_id=aggregate.aggregate_id),
        related_tasks=_get_related_tasks(
            db,
            source_table="analysis_results",
            source_id=analysis.analysis_id,
            aircraft_id=aircraft.aircraft_id,
            aggregate_id=aggregate.aggregate_id,
        ),
        timeline=list_operation_timeline(
            aircraft_id=aircraft.aircraft_id,
            aggregate_id=aggregate.aggregate_id,
            limit=10,
            db=db,
        ),
        available_actions=[],
        recommended_actions=_build_recommended_actions(alert),
    )


def _build_failure_alert_detail(db: Session, failure_id: int) -> OperationAlertDetail:
    failure = db.get(FailureEvent, failure_id)
    if failure is None:
        raise HTTPException(status_code=404, detail="Failure event not found")

    aircraft = db.get(Aircraft, failure.aircraft_id)
    aggregate = db.get(Aggregate, failure.aggregate_id) if failure.aggregate_id else None
    flight = db.get(Flight, failure.flight_id) if failure.flight_id else None
    latest_analysis = _get_latest_analysis_result(db, failure.aggregate_id)
    alert = _operation_alert_from_failure(failure, aircraft, aggregate, latest_analysis)
    return OperationAlertDetail(
        alert=alert,
        source=_serialize_failure(failure),
        aircraft=_serialize_aircraft(aircraft),
        aggregate=_serialize_aggregate(aggregate),
        flight=_serialize_flight(flight),
        failure=_serialize_failure(failure),
        maintenance=None,
        latest_analysis_result=_serialize_analysis_result(latest_analysis),
        related_failures=_get_related_failures(
            db,
            aggregate_id=failure.aggregate_id,
            flight_id=failure.flight_id,
            aircraft_id=failure.aircraft_id,
        ),
        related_maintenance=_get_related_maintenance(
            db,
            failure_id=failure.failure_id,
            aggregate_id=failure.aggregate_id,
            aircraft_id=failure.aircraft_id,
        ),
        related_tasks=_get_related_tasks(
            db,
            source_table="failure_events",
            source_id=failure.failure_id,
            aircraft_id=failure.aircraft_id,
            aggregate_id=failure.aggregate_id,
        ),
        timeline=list_operation_timeline(
            aircraft_id=failure.aircraft_id,
            aggregate_id=failure.aggregate_id,
            limit=10,
            db=db,
        ),
        available_actions=_build_failure_available_actions(failure),
        recommended_actions=_build_recommended_actions(alert),
    )


def _build_maintenance_alert_detail(db: Session, maintenance_id: int) -> OperationAlertDetail:
    maintenance = db.get(MaintenanceEvent, maintenance_id)
    if maintenance is None:
        raise HTTPException(status_code=404, detail="Maintenance event not found")

    aircraft = db.get(Aircraft, maintenance.aircraft_id)
    aggregate = db.get(Aggregate, maintenance.aggregate_id) if maintenance.aggregate_id else None
    failure = db.get(FailureEvent, maintenance.failure_id) if maintenance.failure_id else None
    flight = db.get(Flight, failure.flight_id) if failure and failure.flight_id else None
    latest_analysis = _get_latest_analysis_result(db, maintenance.aggregate_id)
    alert = _operation_alert_from_maintenance(maintenance, aircraft, aggregate, latest_analysis)
    return OperationAlertDetail(
        alert=alert,
        source=_serialize_maintenance(maintenance),
        aircraft=_serialize_aircraft(aircraft),
        aggregate=_serialize_aggregate(aggregate),
        flight=_serialize_flight(flight),
        failure=_serialize_failure(failure),
        maintenance=_serialize_maintenance(maintenance),
        latest_analysis_result=_serialize_analysis_result(latest_analysis),
        related_failures=_get_related_failures(
            db,
            aggregate_id=maintenance.aggregate_id,
            aircraft_id=maintenance.aircraft_id,
        ),
        related_maintenance=_get_related_maintenance(
            db,
            failure_id=maintenance.failure_id,
            aggregate_id=maintenance.aggregate_id,
            aircraft_id=maintenance.aircraft_id,
        ),
        related_tasks=_get_related_tasks(
            db,
            source_table="maintenance_events",
            source_id=maintenance.maintenance_id,
            aircraft_id=maintenance.aircraft_id,
            aggregate_id=maintenance.aggregate_id,
        ),
        timeline=list_operation_timeline(
            aircraft_id=maintenance.aircraft_id,
            aggregate_id=maintenance.aggregate_id,
            limit=10,
            db=db,
        ),
        available_actions=_build_maintenance_available_actions(maintenance),
        recommended_actions=_build_recommended_actions(alert),
    )


def _build_flight_event_detail(db: Session, flight_id: int) -> OperationAlertDetail:
    flight = db.get(Flight, flight_id)
    if flight is None:
        raise HTTPException(status_code=404, detail="Flight not found")

    aircraft = db.get(Aircraft, flight.aircraft_id)
    alert = _operation_alert_from_flight(flight, aircraft)
    return OperationAlertDetail(
        alert=alert,
        source=_serialize_flight(flight),
        aircraft=_serialize_aircraft(aircraft),
        aggregate=None,
        flight=_serialize_flight(flight),
        failure=None,
        maintenance=None,
        latest_analysis_result=None,
        related_failures=_get_related_failures(db, flight_id=flight.flight_id),
        related_maintenance=_get_related_maintenance(db, aircraft_id=flight.aircraft_id),
        related_tasks=_get_related_tasks(
            db,
            source_table="flights",
            source_id=flight.flight_id,
            aircraft_id=flight.aircraft_id,
        ),
        timeline=list_operation_timeline(
            aircraft_id=flight.aircraft_id,
            aggregate_id=None,
            limit=10,
            db=db,
        ),
        available_actions=[],
        recommended_actions=_build_recommended_actions(alert),
    )


def _operation_alert_from_analysis(
    analysis: AnalysisResult,
    aggregate: Aggregate,
    aircraft: Aircraft,
) -> OperationAlert:
    severity = _prediction_severity(analysis)
    return OperationAlert(
        alert_type=_prediction_alert_type(severity),
        severity=severity,
        risk_score=_prediction_risk_score(analysis),
        risk_factors=_prediction_risk_factors(analysis),
        aircraft_id=aircraft.aircraft_id,
        tail_number=aircraft.tail_number,
        aggregate_id=analysis.aggregate_id,
        aggregate_serial_number=aggregate.serial_number,
        source_table="analysis_results",
        source_id=analysis.analysis_id,
        title=(
            "\u041a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0439 RUL-\u043f\u0440\u043e\u0433\u043d\u043e\u0437"
            if severity == SEVERITY_CRITICAL
            else _prediction_alert_title(severity)
        ),
        description=(
            f"{aircraft.tail_number}: {aggregate.aggregate_type} {aggregate.serial_number}; "
            f"RUL {analysis.predicted_rul}; "
            f"\u0441\u0442\u0430\u0442\u0443\u0441: {analysis.rul_status or '-'}."
        ),
        created_at=_to_iso(analysis.created_at),
        details={
            "predicted_rul": analysis.predicted_rul,
            "rul_status": analysis.rul_status,
            "anomaly_detected": analysis.anomaly_detected,
            "anomaly_score": _decimal_to_float(analysis.anomaly_score),
            "model_name": analysis.model_name,
            "model_version": analysis.model_version,
        },
    )


def _operation_alert_from_failure(
    failure: FailureEvent,
    aircraft: Aircraft | None,
    aggregate: Aggregate | None,
    latest_analysis: AnalysisResult | None = None,
) -> OperationAlert:
    is_active = failure.status in ACTIVE_FAILURE_STATUSES
    severity = (
        SEVERITY_CRITICAL
        if is_active and failure.severity in HIGH_FAILURE_SEVERITIES
        else SEVERITY_WARNING
        if is_active
        else SEVERITY_INFO
    )
    tail_number = aircraft.tail_number if aircraft else None
    serial_number = aggregate.serial_number if aggregate else None
    aggregate_type = aggregate.aggregate_type if aggregate else None
    return OperationAlert(
        alert_type="active_failure" if is_active else "failure_event",
        severity=severity,
        risk_score=_failure_risk_score(failure, latest_analysis),
        risk_factors=_failure_risk_factors(failure, latest_analysis),
        aircraft_id=failure.aircraft_id,
        tail_number=tail_number,
        aggregate_id=failure.aggregate_id,
        aggregate_serial_number=serial_number,
        source_table="failure_events",
        source_id=failure.failure_id,
        title="\u0410\u043a\u0442\u0438\u0432\u043d\u044b\u0439 \u043e\u0442\u043a\u0430\u0437" if is_active else "\u041e\u0442\u043a\u0430\u0437",
        description=(
            f"{tail_number or '-'}: {failure.failure_type}; "
            f"\u0430\u0433\u0440\u0435\u0433\u0430\u0442: {serial_number or '-'} "
            f"({aggregate_type or '-'}); "
            f"\u0441\u0442\u0430\u0442\u0443\u0441: {failure.status or '-'}."
        ),
        created_at=_to_iso(failure.failure_date),
        details={
            "failure_type": failure.failure_type,
            "failure_status": failure.status,
            "failure_severity": failure.severity,
            "flight_id": failure.flight_id,
            "flight_phase": failure.flight_phase,
        },
    )


def _operation_alert_from_maintenance(
    maintenance: MaintenanceEvent,
    aircraft: Aircraft | None,
    aggregate: Aggregate | None,
    latest_analysis: AnalysisResult | None = None,
) -> OperationAlert:
    is_active = maintenance.status in ACTIVE_MAINTENANCE_STATUSES
    tail_number = aircraft.tail_number if aircraft else None
    serial_number = aggregate.serial_number if aggregate else None
    aggregate_type = aggregate.aggregate_type if aggregate else None
    return OperationAlert(
        alert_type="active_maintenance" if is_active else "maintenance_event",
        severity=(
            SEVERITY_WARNING
            if is_active and maintenance.failure_id
            else SEVERITY_INFO
        ),
        risk_score=_maintenance_risk_score(maintenance, latest_analysis),
        risk_factors=_maintenance_risk_factors(maintenance, latest_analysis),
        aircraft_id=maintenance.aircraft_id,
        tail_number=tail_number,
        aggregate_id=maintenance.aggregate_id,
        aggregate_serial_number=serial_number,
        source_table="maintenance_events",
        source_id=maintenance.maintenance_id,
        title=(
            "\u0422\u041e \u043f\u043e \u043e\u0442\u043a\u0430\u0437\u0443"
            if is_active and maintenance.failure_id
            else "\u0410\u043a\u0442\u0438\u0432\u043d\u043e\u0435 \u0422\u041e"
            if is_active
            else "\u041c\u0435\u0440\u043e\u043f\u0440\u0438\u044f\u0442\u0438\u0435 \u0422\u041e"
        ),
        description=(
            f"{tail_number or '-'}: {maintenance.maintenance_type}; "
            f"\u0430\u0433\u0440\u0435\u0433\u0430\u0442: {serial_number or '-'} "
            f"({aggregate_type or '-'}); "
            f"\u0441\u0442\u0430\u0442\u0443\u0441: {maintenance.status or '-'}."
        ),
        created_at=_to_iso(maintenance.planned_date),
        details={
            "maintenance_type": maintenance.maintenance_type,
            "maintenance_status": maintenance.status,
            "maintenance_reason": maintenance.maintenance_reason,
            "failure_id": maintenance.failure_id,
        },
    )


def _operation_alert_from_flight(flight: Flight, aircraft: Aircraft | None) -> OperationAlert:
    tail_number = aircraft.tail_number if aircraft else None
    return OperationAlert(
        alert_type="flight_event",
        severity=SEVERITY_INFO,
        risk_score=10,
        risk_factors=["Рейс используется как контекст эксплуатации"],
        aircraft_id=flight.aircraft_id,
        tail_number=tail_number,
        aggregate_id=None,
        aggregate_serial_number=None,
        source_table="flights",
        source_id=flight.flight_id,
        title="\u041f\u043e\u043b\u0435\u0442",
        description=(
            f"{tail_number or '-'}: {flight.flight_number or '-'}; "
            f"{flight.departure_airport or '-'} -> {flight.arrival_airport or '-'}."
        ),
        created_at=_to_iso(flight.departure_time),
        details={
            "flight_number": flight.flight_number,
            "departure_airport": flight.departure_airport,
            "arrival_airport": flight.arrival_airport,
            "weather_conditions": flight.weather_conditions,
            "status": flight.status,
        },
    )


def _build_failure_available_actions(failure: FailureEvent) -> list[OperationAvailableAction]:
    return [
        OperationAvailableAction(
            action_type="update_failure_status",
            label=_status_action_label(next_status),
            target_status=next_status,
            method="PATCH",
            endpoint=f"/api/failures/{failure.failure_id}/status",
            description=_status_action_description(failure.status, next_status),
        )
        for next_status in get_failure_next_statuses(failure.status)
    ]


def _build_maintenance_available_actions(maintenance: MaintenanceEvent) -> list[OperationAvailableAction]:
    return [
        OperationAvailableAction(
            action_type="update_maintenance_status",
            label=_status_action_label(next_status),
            target_status=next_status,
            method="PATCH",
            endpoint=f"/api/maintenance/{maintenance.maintenance_id}/status",
            requires_result=next_status == MAINTENANCE_STATUS_COMPLETED,
            description=_status_action_description(maintenance.status, next_status),
        )
        for next_status in get_maintenance_next_statuses(maintenance.status)
    ]


def _status_action_label(status: str) -> str:
    return f"\u041f\u0435\u0440\u0435\u0432\u0435\u0441\u0442\u0438 \u0432 '{status}'"


def _status_action_description(current_status: str | None, next_status: str) -> str:
    return (
        "\u0418\u0437\u043c\u0435\u043d\u0438\u0442\u044c "
        f"\u0441\u0442\u0430\u0442\u0443\u0441: {current_status or '-'} -> {next_status}."
    )


def _audit_log_matches_context(
    audit_log: AuditLog,
    aircraft_id: int | None,
    aggregate_id: int | None,
) -> bool:
    details = audit_log.details or {}
    if aircraft_id is not None and _details_int(details, "aircraft_id") != aircraft_id:
        return False
    if aggregate_id is not None and _details_int(details, "aggregate_id") != aggregate_id:
        return False
    return True


def _audit_aircraft_ids(audit_logs: list[AuditLog]) -> set[int]:
    return {
        aircraft_id
        for audit_log in audit_logs
        if (aircraft_id := _details_int(audit_log.details or {}, "aircraft_id")) is not None
    }


def _audit_aggregate_ids(audit_logs: list[AuditLog]) -> set[int]:
    return {
        aggregate_id
        for audit_log in audit_logs
        if (aggregate_id := _details_int(audit_log.details or {}, "aggregate_id")) is not None
    }


def _get_aircraft_map(db: Session, aircraft_ids: set[int]) -> dict[int, Aircraft]:
    if not aircraft_ids:
        return {}
    aircraft_list = db.scalars(select(Aircraft).where(Aircraft.aircraft_id.in_(aircraft_ids)))
    return {aircraft.aircraft_id: aircraft for aircraft in aircraft_list}


def _get_aggregate_map(db: Session, aggregate_ids: set[int]) -> dict[int, Aggregate]:
    if not aggregate_ids:
        return {}
    aggregate_list = db.scalars(select(Aggregate).where(Aggregate.aggregate_id.in_(aggregate_ids)))
    return {aggregate.aggregate_id: aggregate for aggregate in aggregate_list}


def _audit_title(audit_log: AuditLog) -> str:
    if audit_log.action == "status_changed":
        return "\u0418\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0435 \u0441\u0442\u0430\u0442\u0443\u0441\u0430"
    return "\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 \u0432 \u0441\u0438\u0441\u0442\u0435\u043c\u0435"


def _audit_description(audit_log: AuditLog) -> str:
    actor = audit_log.actor or "\u0441\u0438\u0441\u0442\u0435\u043c\u0430"

    if audit_log.action == "status_changed":
        return (
            f"{actor}: "
            f"\u0441\u0442\u0430\u0442\u0443\u0441 "
            f"{audit_log.old_value or '-'} -> {audit_log.new_value or '-'}."
        )
    return f"{actor}: {_audit_action_label(audit_log.action)}."


def _audit_action_label(action: str) -> str:
    labels = {
        "completed": "\u0437\u0430\u0432\u0435\u0440\u0448\u0435\u043d\u043e",
        "updated": "\u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u043e",
        "created": "\u0441\u043e\u0437\u0434\u0430\u043d\u043e",
        "cancelled": "\u043e\u0442\u043c\u0435\u043d\u0435\u043d\u043e",
        "reopened": "\u0432\u0435\u0440\u043d\u0443\u0442\u043e \u0432 \u0440\u0430\u0431\u043e\u0442\u0443",
    }
    return labels.get(action, action)


def _details_int(details: dict[str, Any], key: str) -> int | None:
    value = details.get(key)
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _alert_sort_key(alert: OperationAlert) -> tuple[int, int, float, int]:
    severity_order = {
        SEVERITY_CRITICAL: 0,
        SEVERITY_WARNING: 1,
        SEVERITY_INFO: 2,
    }
    return (
        -alert.risk_score,
        severity_order.get(alert.severity, 9),
        -_timestamp(alert.created_at),
        -alert.source_id,
    )


def _filter_significant_alerts(alerts: list[OperationAlert]) -> list[OperationAlert]:
    significant_alerts = [
        alert for alert in alerts if alert.risk_score >= MIN_OPERATION_ALERT_RISK_SCORE
    ]
    return significant_alerts or alerts


def _prediction_risk_score(analysis: AnalysisResult) -> int:
    score = 20
    score += _rul_risk_points(analysis.predicted_rul)
    score += _anomaly_risk_points(analysis.anomaly_score)

    if analysis.rul_status == RUL_STATUS_CRITICAL:
        score += 25
    elif analysis.rul_status == RUL_STATUS_WARNING:
        score += 12

    if analysis.anomaly_detected:
        score += 5

    score = _clamp_score(score)

    if analysis.rul_status == RUL_STATUS_CRITICAL or analysis.anomaly_detected:
        return max(score, CRITICAL_OPERATION_ALERT_RISK_SCORE)
    if analysis.rul_status == RUL_STATUS_WARNING:
        return max(score, WARNING_OPERATION_ALERT_RISK_SCORE)
    return score


def _prediction_risk_factors(analysis: AnalysisResult) -> list[str]:
    factors: list[str] = []
    if analysis.predicted_rul <= 20:
        factors.append("Критически низкий прогноз RUL")
    elif analysis.predicted_rul <= 50:
        factors.append("RUL требует контроля")

    if analysis.anomaly_detected:
        factors.append("Обнаружены признаки аномального поведения")
    if analysis.anomaly_score is not None and analysis.anomaly_score >= Decimal("0.45"):
        factors.append("Повышенный показатель аномальности")
    if analysis.rul_status:
        factors.append(f"Статус RUL: {analysis.rul_status}")
    return factors or ["Сохраненный результат RUL-анализа"]


def _failure_risk_score(failure: FailureEvent, latest_analysis: AnalysisResult | None = None) -> int:
    score = 25
    if failure.status in ACTIVE_FAILURE_STATUSES:
        score += 15

    severity_points = {
        "Критическая": 45,
        "Высокая": 38,
        "Средняя": 22,
        "Низкая": 8,
    }
    score += severity_points.get(failure.severity or "", 12)

    if failure.flight_phase in {"Взлет", "Набор высоты", "Посадка"}:
        score += 5

    score += _latest_analysis_context_points(latest_analysis)

    return _clamp_score(score)


def _failure_risk_factors(failure: FailureEvent, latest_analysis: AnalysisResult | None = None) -> list[str]:
    factors = [f"Серьезность отказа: {failure.severity or '-'}"]
    if failure.status in ACTIVE_FAILURE_STATUSES:
        factors.append("Отказ находится в активном статусе")
    if failure.flight_phase:
        factors.append(f"Фаза обнаружения: {failure.flight_phase}")
    factors.extend(_latest_analysis_context_factors(latest_analysis))
    return factors


def _maintenance_risk_score(maintenance: MaintenanceEvent, latest_analysis: AnalysisResult | None = None) -> int:
    score = 15
    if maintenance.status == "В процессе":
        score += 18
    elif maintenance.status == "Запланировано":
        score += 10

    if maintenance.failure_id is not None:
        score += 28

    if (
        maintenance.status in ACTIVE_MAINTENANCE_STATUSES
        and maintenance.planned_date is not None
        and maintenance.planned_date < date.today()
    ):
        score += 15

    score += _latest_analysis_context_points(latest_analysis)

    return _clamp_score(score)


def _maintenance_risk_factors(maintenance: MaintenanceEvent, latest_analysis: AnalysisResult | None = None) -> list[str]:
    factors = [f"Статус ТО: {maintenance.status or '-'}"]
    if maintenance.failure_id is not None:
        factors.append("ТО связано с отказом")
    if (
        maintenance.status in ACTIVE_MAINTENANCE_STATUSES
        and maintenance.planned_date is not None
        and maintenance.planned_date < date.today()
    ):
        factors.append("Плановая дата ТО уже наступила")
    factors.extend(_latest_analysis_context_factors(latest_analysis))
    return factors


def _latest_analysis_context_points(analysis: AnalysisResult | None) -> int:
    if analysis is None:
        return 0

    score = 0
    if analysis.rul_status == RUL_STATUS_CRITICAL:
        score += 30
    elif analysis.rul_status == RUL_STATUS_WARNING:
        score += 10

    if analysis.anomaly_detected:
        score += 5

    return min(score, 35)


def _latest_analysis_context_factors(analysis: AnalysisResult | None) -> list[str]:
    if analysis is None:
        return []

    factors: list[str] = []
    if analysis.rul_status == RUL_STATUS_CRITICAL:
        factors.append("Последний RUL-прогноз агрегата: критический")
    elif analysis.rul_status == RUL_STATUS_WARNING:
        factors.append("Последний RUL-прогноз агрегата требует внимания")

    if analysis.anomaly_detected:
        factors.append("Последний RUL-анализ выявил аномалию")

    return factors


def _rul_risk_points(predicted_rul: int | None) -> int:
    if predicted_rul is None:
        return 0
    if predicted_rul <= 0:
        return 35
    if predicted_rul <= 10:
        return 32
    if predicted_rul <= 20:
        return 28
    if predicted_rul <= 50:
        return 18
    if predicted_rul <= 80:
        return 8
    return 0


def _anomaly_risk_points(anomaly_score: Decimal | None) -> int:
    if anomaly_score is None:
        return 0
    return min(25, int(round(float(anomaly_score) * 25)))


def _clamp_score(value: int) -> int:
    return max(0, min(100, value))


def _timeline_sort_key(event: OperationTimelineEvent) -> tuple[float, int]:
    return (
        -_timestamp(event.event_date),
        -event.source_id,
    )


def _timestamp(value: str | None) -> float:
    if value is None:
        return 0.0
    try:
        return datetime.fromisoformat(value).timestamp()
    except ValueError:
        return datetime.combine(date.fromisoformat(value), datetime.min.time()).timestamp()


def _to_iso(value: date | datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _decimal_to_float(value: Decimal | None) -> float | None:
    if value is None:
        return None
    return float(value)


def _prediction_severity(analysis: AnalysisResult) -> str:
    if analysis.rul_status == RUL_STATUS_CRITICAL or analysis.anomaly_detected:
        return SEVERITY_CRITICAL
    if analysis.rul_status == RUL_STATUS_WARNING:
        return SEVERITY_WARNING
    return SEVERITY_INFO


def _prediction_alert_type(severity: str) -> str:
    if severity == SEVERITY_CRITICAL:
        return "critical_prediction"
    if severity == SEVERITY_WARNING:
        return "warning_prediction"
    return "prediction"


def _prediction_alert_title(severity: str) -> str:
    if severity == SEVERITY_WARNING:
        return (
            "RUL-\u043f\u0440\u043e\u0433\u043d\u043e\u0437 "
            "\u0442\u0440\u0435\u0431\u0443\u0435\u0442 "
            "\u0432\u043d\u0438\u043c\u0430\u043d\u0438\u044f"
        )
    return "RUL-\u0430\u043d\u0430\u043b\u0438\u0437"


def _get_latest_analysis_result(db: Session, aggregate_id: int | None) -> AnalysisResult | None:
    if aggregate_id is None:
        return None
    return db.scalar(
        select(AnalysisResult)
        .where(AnalysisResult.aggregate_id == aggregate_id)
        .order_by(AnalysisResult.created_at.desc(), AnalysisResult.analysis_id.desc())
        .limit(1)
    )


def _get_related_failures(
    db: Session,
    *,
    aggregate_id: int | None = None,
    flight_id: int | None = None,
    aircraft_id: int | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    query = select(FailureEvent).order_by(FailureEvent.failure_date.desc(), FailureEvent.failure_id.desc()).limit(limit)
    if aggregate_id is not None:
        query = query.where(FailureEvent.aggregate_id == aggregate_id)
    elif flight_id is not None:
        query = query.where(FailureEvent.flight_id == flight_id)
    elif aircraft_id is not None:
        query = query.where(FailureEvent.aircraft_id == aircraft_id)
    else:
        return []
    return [_serialize_failure(failure) for failure in db.scalars(query)]


def _get_related_maintenance(
    db: Session,
    *,
    failure_id: int | None = None,
    aggregate_id: int | None = None,
    aircraft_id: int | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    query = (
        select(MaintenanceEvent)
        .order_by(MaintenanceEvent.planned_date.desc(), MaintenanceEvent.maintenance_id.desc())
        .limit(limit)
    )
    if failure_id is not None:
        query = query.where(MaintenanceEvent.failure_id == failure_id)
    elif aggregate_id is not None:
        query = query.where(MaintenanceEvent.aggregate_id == aggregate_id)
    elif aircraft_id is not None:
        query = query.where(MaintenanceEvent.aircraft_id == aircraft_id)
    else:
        return []
    return [_serialize_maintenance(maintenance) for maintenance in db.scalars(query)]


def _get_related_tasks(
    db: Session,
    *,
    source_table: str | None = None,
    source_id: int | None = None,
    aircraft_id: int | None = None,
    aggregate_id: int | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    conditions = []
    if source_table is not None and source_id is not None:
        conditions.append(and_(Task.source_table == source_table, Task.source_id == source_id))
    if aggregate_id is not None:
        conditions.append(Task.aggregate_id == aggregate_id)
    elif aircraft_id is not None:
        conditions.append(Task.aircraft_id == aircraft_id)

    if not conditions:
        return []

    query = (
        select(Task)
        .where(or_(*conditions))
        .order_by(Task.created_at.desc(), Task.task_id.desc())
        .limit(limit)
    )
    return [_serialize_task(task) for task in db.scalars(query)]


def _serialize_aircraft(aircraft: Aircraft | None) -> dict[str, Any] | None:
    if aircraft is None:
        return None
    return {
        "aircraft_id": aircraft.aircraft_id,
        "tail_number": aircraft.tail_number,
        "model": aircraft.model,
        "manufacturer": aircraft.manufacturer,
        "aircraft_type": aircraft.aircraft_type,
        "year_of_manufacture": aircraft.year_of_manufacture,
        "status": aircraft.status,
    }


def _serialize_aggregate(aggregate: Aggregate | None) -> dict[str, Any] | None:
    if aggregate is None:
        return None
    return {
        "aggregate_id": aggregate.aggregate_id,
        "aircraft_id": aggregate.aircraft_id,
        "serial_number": aggregate.serial_number,
        "position": aggregate.position,
        "model": aggregate.model,
        "manufacturer": aggregate.manufacturer,
        "installation_date": _to_iso(aggregate.installation_date),
        "total_cycles": aggregate.total_cycles,
        "status": aggregate.status,
        "source_unit_number": aggregate.source_unit_number,
        "aggregate_type": aggregate.aggregate_type,
    }


def _serialize_flight(flight: Flight | None) -> dict[str, Any] | None:
    if flight is None:
        return None
    return {
        "flight_id": flight.flight_id,
        "aircraft_id": flight.aircraft_id,
        "flight_number": flight.flight_number,
        "departure_airport": flight.departure_airport,
        "arrival_airport": flight.arrival_airport,
        "departure_time": _to_iso(flight.departure_time),
        "arrival_time": _to_iso(flight.arrival_time),
        "flight_hours": _decimal_to_float(flight.flight_hours),
        "weather_conditions": flight.weather_conditions,
        "status": flight.status,
    }


def _serialize_failure(failure: FailureEvent | None) -> dict[str, Any] | None:
    if failure is None:
        return None
    return {
        "failure_id": failure.failure_id,
        "aircraft_id": failure.aircraft_id,
        "aggregate_id": failure.aggregate_id,
        "flight_id": failure.flight_id,
        "failure_date": _to_iso(failure.failure_date),
        "failure_type": failure.failure_type,
        "severity": failure.severity,
        "flight_phase": failure.flight_phase,
        "description": failure.description,
        "status": failure.status,
    }


def _serialize_maintenance(maintenance: MaintenanceEvent | None) -> dict[str, Any] | None:
    if maintenance is None:
        return None
    return {
        "maintenance_id": maintenance.maintenance_id,
        "aircraft_id": maintenance.aircraft_id,
        "aggregate_id": maintenance.aggregate_id,
        "failure_id": maintenance.failure_id,
        "maintenance_type": maintenance.maintenance_type,
        "maintenance_reason": maintenance.maintenance_reason,
        "planned_date": _to_iso(maintenance.planned_date),
        "completed_date": _to_iso(maintenance.completed_date),
        "description": maintenance.description,
        "result": maintenance.result,
        "status": maintenance.status,
    }


def _serialize_analysis_result(analysis: AnalysisResult | None) -> dict[str, Any] | None:
    if analysis is None:
        return None
    return {
        "analysis_id": analysis.analysis_id,
        "aggregate_id": analysis.aggregate_id,
        "telemetry_id": analysis.telemetry_id,
        "cycle_number": analysis.cycle_number,
        "predicted_rul": analysis.predicted_rul,
        "prediction_error": analysis.prediction_error,
        "rul_status": analysis.rul_status,
        "anomaly_detected": analysis.anomaly_detected,
        "anomaly_score": _decimal_to_float(analysis.anomaly_score),
        "model_name": analysis.model_name,
        "model_version": analysis.model_version,
        "explanation": analysis.explanation,
        "created_at": _to_iso(analysis.created_at),
    }


def _serialize_task(task: Task) -> dict[str, Any]:
    return {
        "task_id": task.task_id,
        "source_table": task.source_table,
        "source_id": task.source_id,
        "ai_explanation_id": task.ai_explanation_id,
        "aircraft_id": task.aircraft_id,
        "aggregate_id": task.aggregate_id,
        "title": task.title,
        "description": task.description,
        "priority": task.priority,
        "status": task.status,
        "assigned_user_id": task.assigned_user_id,
        "assigned_to": task.assigned_to,
        "created_by_user_id": task.created_by_user_id,
        "created_by": task.created_by,
        "due_date": _to_iso(task.due_date),
        "completion_result": task.completion_result,
        "source_resolution": task.source_resolution,
        "completed_at": _to_iso(task.completed_at),
        "created_at": _to_iso(task.created_at),
        "updated_at": _to_iso(task.updated_at),
    }


def _build_recommended_actions(alert: OperationAlert) -> list[str]:
    if alert.source_table == "analysis_results" and alert.severity == SEVERITY_CRITICAL:
        return [
            "\u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0430\u0433\u0440\u0435\u0433\u0430\u0442 \u0438 \u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0435 \u0442\u0435\u043b\u0435\u043c\u0435\u0442\u0440\u0438\u0447\u0435\u0441\u043a\u0438\u0435 \u0437\u043d\u0430\u0447\u0435\u043d\u0438\u044f.",
            "\u041d\u0430\u0437\u043d\u0430\u0447\u0438\u0442\u044c \u0432\u043d\u0435\u043f\u043b\u0430\u043d\u043e\u0432\u0443\u044e \u0434\u0438\u0430\u0433\u043d\u043e\u0441\u0442\u0438\u043a\u0443.",
            "\u041e\u0446\u0435\u043d\u0438\u0442\u044c \u043d\u0435\u043e\u0431\u0445\u043e\u0434\u0438\u043c\u043e\u0441\u0442\u044c \u043e\u0433\u0440\u0430\u043d\u0438\u0447\u0435\u043d\u0438\u044f \u044d\u043a\u0441\u043f\u043b\u0443\u0430\u0442\u0430\u0446\u0438\u0438.",
        ]
    if alert.source_table == "analysis_results":
        return [
            "\u041f\u043e\u0441\u0442\u0430\u0432\u0438\u0442\u044c \u0430\u0433\u0440\u0435\u0433\u0430\u0442 \u043d\u0430 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c.",
            "\u0421\u0440\u0430\u0432\u043d\u0438\u0442\u044c \u043f\u0440\u043e\u0433\u043d\u043e\u0437 \u0441 \u0438\u0441\u0442\u043e\u0440\u0438\u0435\u0439 \u043e\u0442\u043a\u0430\u0437\u043e\u0432 \u0438 \u0422\u041e.",
        ]
    if alert.source_table == "failure_events":
        return [
            "\u0417\u0430\u0444\u0438\u043a\u0441\u0438\u0440\u043e\u0432\u0430\u0442\u044c \u043f\u0440\u0438\u0447\u0438\u043d\u0443 \u043e\u0442\u043a\u0430\u0437\u0430.",
            "\u0421\u0432\u044f\u0437\u0430\u0442\u044c \u043e\u0442\u043a\u0430\u0437 \u0441 \u0437\u0430\u0434\u0430\u0447\u0435\u0439 \u0422\u041e.",
            "\u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u043f\u043e\u043b\u0435\u0442 \u0438 \u0444\u0430\u0437\u0443, \u0432 \u043a\u043e\u0442\u043e\u0440\u043e\u0439 \u043e\u0442\u043a\u0430\u0437 \u0431\u044b\u043b \u043e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d.",
        ]
    if alert.source_table == "maintenance_events":
        return [
            "\u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0441\u0440\u043e\u043a\u0438 \u0438 \u0441\u0442\u0430\u0442\u0443\u0441 \u0422\u041e.",
            "\u0421\u0432\u0435\u0440\u0438\u0442\u044c \u0422\u041e \u0441\u043e \u0441\u0432\u044f\u0437\u0430\u043d\u043d\u044b\u043c \u043e\u0442\u043a\u0430\u0437\u043e\u043c \u0438 RUL-\u043f\u0440\u043e\u0433\u043d\u043e\u0437\u043e\u043c.",
        ]
    return [
        "\u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0441\u0432\u044f\u0437\u0430\u043d\u043d\u044b\u0435 \u0441\u043e\u0431\u044b\u0442\u0438\u044f \u0432 \u0445\u0440\u043e\u043d\u043e\u043b\u043e\u0433\u0438\u0438.",
    ]


def _latest_analysis_ids_subquery():
    ranked_analysis = (
        select(
            AnalysisResult.analysis_id.label("analysis_id"),
            func.row_number()
            .over(
                partition_by=AnalysisResult.aggregate_id,
                order_by=(AnalysisResult.created_at.desc(), AnalysisResult.analysis_id.desc()),
            )
            .label("row_number"),
        )
        .subquery()
    )
    return (
        select(ranked_analysis.c.analysis_id)
        .where(ranked_analysis.c.row_number == 1)
        .subquery()
    )


def _critical_prediction_condition():
    return or_(
        AnalysisResult.rul_status == RUL_STATUS_CRITICAL,
        AnalysisResult.anomaly_detected.is_(True),
    )


def _warning_prediction_condition():
    return and_(
        AnalysisResult.rul_status == RUL_STATUS_WARNING,
        AnalysisResult.anomaly_detected.is_(False),
    )


def _prediction_alert_priority():
    return case(
        (_critical_prediction_condition(), 0),
        else_=1,
    )


def _failure_alert_priority():
    return case(
        (FailureEvent.severity.in_(HIGH_FAILURE_SEVERITIES), 0),
        else_=1,
    )


def _maintenance_alert_priority():
    return case(
        (MaintenanceEvent.failure_id.is_not(None), 0),
        else_=1,
    )


def _count_rows(db: Session, model: type) -> int:
    return db.scalar(select(func.count()).select_from(model)) or 0


def _count_where(db: Session, model: type, condition) -> int:
    return db.scalar(select(func.count()).select_from(model).where(condition)) or 0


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


def _build_overall_status(critical_alerts_count: int, warning_alerts_count: int) -> str:
    if critical_alerts_count > 0:
        return SEVERITY_CRITICAL
    if warning_alerts_count > 0:
        return SEVERITY_WARNING
    return SEVERITY_NORMAL


def _build_overall_message(overall_status: str) -> str:
    if overall_status == SEVERITY_CRITICAL:
        return "\u0415\u0441\u0442\u044c \u043a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0435 \u0441\u043e\u0431\u044b\u0442\u0438\u044f"
    if overall_status == SEVERITY_WARNING:
        return "\u0415\u0441\u0442\u044c \u0441\u043e\u0431\u044b\u0442\u0438\u044f, \u0442\u0440\u0435\u0431\u0443\u044e\u0449\u0438\u0435 \u0432\u043d\u0438\u043c\u0430\u043d\u0438\u044f"
    return "\u0421\u0438\u0441\u0442\u0435\u043c\u0430 \u0432 \u043d\u043e\u0440\u043c\u0435"
