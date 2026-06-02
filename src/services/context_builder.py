from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from src.database.models import (
    Aircraft,
    Aggregate,
    AnalysisResult,
    FailureEvent,
    Flight,
    MaintenanceEvent,
    TelemetryRecord,
)


RISK_HIGH = "\u0412\u044b\u0441\u043e\u043a\u0438\u0439"
RISK_MEDIUM = "\u0421\u0440\u0435\u0434\u043d\u0438\u0439"
RISK_LOW = "\u041d\u0438\u0437\u043a\u0438\u0439"

FAILURE_CLOSED_STATUSES = (
    "\u0417\u0430\u043a\u0440\u044b\u0442",
    "\u0423\u0441\u0442\u0440\u0430\u043d\u0435\u043d",
    "\u041e\u0442\u043c\u0435\u043d\u0435\u043d",
)
MAINTENANCE_CLOSED_STATUSES = (
    "\u0412\u044b\u043f\u043e\u043b\u043d\u0435\u043d\u043e",
    "\u0417\u0430\u0432\u0435\u0440\u0448\u0435\u043d\u043e",
    "\u0417\u0430\u043a\u0440\u044b\u0442\u043e",
    "\u041e\u0442\u043c\u0435\u043d\u0435\u043d\u043e",
)
SEVERE_FAILURE_LEVELS = (
    "\u0412\u044b\u0441\u043e\u043a\u0430\u044f",
    "\u041a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
)
ATTENTION_STATUS_MARKERS = (
    "\u043f\u0440\u043e\u0432\u0435\u0440",
    "\u0434\u0438\u0430\u0433\u043d\u043e\u0441\u0442",
    "\u0440\u0435\u043c\u043e\u043d\u0442",
    "\u043e\u0442\u043a\u0430\u0437",
)


class AggregateContextNotFoundError(LookupError):
    """Raised when aggregate context cannot be built."""


class FailureContextNotFoundError(LookupError):
    """Raised when failure context cannot be built."""


@dataclass(frozen=True)
class RiskSummaryContext:
    level: str
    summary: str
    factors: list[str]


@dataclass(frozen=True)
class FailureWithFlightContext:
    failure: FailureEvent
    flight_number: str | None


@dataclass(frozen=True)
class AggregateOverviewContext:
    aggregate: Aggregate
    aircraft: Aircraft
    telemetry_count: int
    latest_cycle_number: int | None
    latest_telemetry: TelemetryRecord | None
    recent_telemetry_records: list[TelemetryRecord]
    failures_count: int
    maintenance_count: int
    recent_failures: list[FailureWithFlightContext]
    maintenance_events: list[MaintenanceEvent]
    latest_analysis_result: AnalysisResult | None
    risk: RiskSummaryContext


@dataclass(frozen=True)
class FailureExplanationContext:
    failure: FailureEvent
    aircraft: Aircraft
    aggregate: Aggregate | None
    flight: Flight | None
    maintenance_events: list[MaintenanceEvent]
    aggregate_recent_failures: list[FailureWithFlightContext]
    aggregate_recent_telemetry_records: list[TelemetryRecord]
    aggregate_telemetry_count: int
    aggregate_latest_cycle_number: int | None
    aggregate_risk: RiskSummaryContext | None
    aggregate_latest_analysis_result: AnalysisResult | None


def build_aggregate_overview_context(db: Session, aggregate_id: int) -> AggregateOverviewContext:
    aggregate = db.get(Aggregate, aggregate_id)
    if aggregate is None:
        raise AggregateContextNotFoundError("Aggregate not found")

    aircraft = db.get(Aircraft, aggregate.aircraft_id)
    if aircraft is None:
        raise AggregateContextNotFoundError("Aircraft not found")

    telemetry_count = db.scalar(
        select(func.count()).select_from(TelemetryRecord).where(TelemetryRecord.aggregate_id == aggregate_id)
    ) or 0
    recent_telemetry_records = list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.aggregate_id == aggregate_id)
            .order_by(TelemetryRecord.cycle_number.desc(), TelemetryRecord.telemetry_id.desc())
            .limit(5)
        )
    )
    latest_telemetry = recent_telemetry_records[0] if recent_telemetry_records else None
    latest_cycle_number = latest_telemetry.cycle_number if latest_telemetry else None

    recent_failure_rows = db.execute(
        select(FailureEvent, Flight.flight_number)
        .join(Flight, Flight.flight_id == FailureEvent.flight_id, isouter=True)
        .where(FailureEvent.aggregate_id == aggregate_id)
        .order_by(FailureEvent.failure_date.desc(), FailureEvent.failure_id.desc())
        .limit(5)
    ).all()
    maintenance_events = list(
        db.scalars(
            select(MaintenanceEvent)
            .where(MaintenanceEvent.aggregate_id == aggregate_id)
            .order_by(
                MaintenanceEvent.planned_date.desc(),
                MaintenanceEvent.completed_date.desc(),
                MaintenanceEvent.maintenance_id.desc(),
            )
            .limit(5)
        )
    )

    failures_count = db.scalar(
        select(func.count()).select_from(FailureEvent).where(FailureEvent.aggregate_id == aggregate_id)
    ) or 0
    maintenance_count = db.scalar(
        select(func.count()).select_from(MaintenanceEvent).where(MaintenanceEvent.aggregate_id == aggregate_id)
    ) or 0
    active_failures_count = db.scalar(_active_failures_count_query(aggregate_id)) or 0
    severe_active_failures_count = db.scalar(_severe_active_failures_count_query(aggregate_id)) or 0
    open_maintenance_count = db.scalar(_open_maintenance_count_query(aggregate_id)) or 0
    latest_analysis_result = db.scalar(
        select(AnalysisResult)
        .where(AnalysisResult.aggregate_id == aggregate_id)
        .order_by(AnalysisResult.created_at.desc(), AnalysisResult.analysis_id.desc())
        .limit(1)
    )

    return AggregateOverviewContext(
        aggregate=aggregate,
        aircraft=aircraft,
        telemetry_count=telemetry_count,
        latest_cycle_number=latest_cycle_number,
        latest_telemetry=latest_telemetry,
        recent_telemetry_records=recent_telemetry_records,
        failures_count=failures_count,
        maintenance_count=maintenance_count,
        recent_failures=[
            FailureWithFlightContext(failure=failure, flight_number=flight_number)
            for failure, flight_number in recent_failure_rows
        ],
        maintenance_events=maintenance_events,
        latest_analysis_result=latest_analysis_result,
        risk=build_aggregate_risk_summary(
            aggregate=aggregate,
            active_failures_count=active_failures_count,
            severe_active_failures_count=severe_active_failures_count,
            open_maintenance_count=open_maintenance_count,
            telemetry_count=telemetry_count,
            latest_cycle_number=latest_cycle_number,
        ),
    )


def build_failure_explanation_context(db: Session, failure_id: int) -> FailureExplanationContext:
    failure = db.get(FailureEvent, failure_id)
    if failure is None:
        raise FailureContextNotFoundError("Failure event not found")

    aircraft = db.get(Aircraft, failure.aircraft_id)
    if aircraft is None:
        raise FailureContextNotFoundError("Aircraft not found")

    aggregate = db.get(Aggregate, failure.aggregate_id) if failure.aggregate_id is not None else None
    flight = db.get(Flight, failure.flight_id) if failure.flight_id is not None else None
    maintenance_events = list(
        db.scalars(
            select(MaintenanceEvent)
            .where(MaintenanceEvent.failure_id == failure_id)
            .order_by(
                MaintenanceEvent.planned_date.desc(),
                MaintenanceEvent.completed_date.desc(),
                MaintenanceEvent.maintenance_id.desc(),
            )
        )
    )

    aggregate_recent_failures: list[FailureWithFlightContext] = []
    aggregate_recent_telemetry_records: list[TelemetryRecord] = []
    aggregate_telemetry_count = 0
    aggregate_latest_cycle_number: int | None = None
    aggregate_risk: RiskSummaryContext | None = None
    aggregate_latest_analysis_result: AnalysisResult | None = None

    if aggregate is not None:
        aggregate_context = build_aggregate_overview_context(db, aggregate.aggregate_id)
        aggregate_recent_failures = aggregate_context.recent_failures
        aggregate_recent_telemetry_records = aggregate_context.recent_telemetry_records
        aggregate_telemetry_count = aggregate_context.telemetry_count
        aggregate_latest_cycle_number = aggregate_context.latest_cycle_number
        aggregate_risk = aggregate_context.risk
        aggregate_latest_analysis_result = aggregate_context.latest_analysis_result

    return FailureExplanationContext(
        failure=failure,
        aircraft=aircraft,
        aggregate=aggregate,
        flight=flight,
        maintenance_events=maintenance_events,
        aggregate_recent_failures=aggregate_recent_failures,
        aggregate_recent_telemetry_records=aggregate_recent_telemetry_records,
        aggregate_telemetry_count=aggregate_telemetry_count,
        aggregate_latest_cycle_number=aggregate_latest_cycle_number,
        aggregate_risk=aggregate_risk,
        aggregate_latest_analysis_result=aggregate_latest_analysis_result,
    )


def build_aggregate_risk_summary(
    aggregate: Aggregate,
    active_failures_count: int,
    severe_active_failures_count: int,
    open_maintenance_count: int,
    telemetry_count: int,
    latest_cycle_number: int | None,
) -> RiskSummaryContext:
    status = aggregate.status or "\u0421\u0442\u0430\u0442\u0443\u0441 \u043d\u0435 \u0443\u043a\u0430\u0437\u0430\u043d"
    status_normalized = status.lower()
    factors = [f"\u0421\u0442\u0430\u0442\u0443\u0441 \u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0430: {status}."]

    if severe_active_failures_count > 0:
        level = RISK_HIGH
        factors.append(
            "\u0415\u0441\u0442\u044c \u0430\u043a\u0442\u0438\u0432\u043d\u044b\u0435 "
            "\u043e\u0442\u043a\u0430\u0437\u044b \u0432\u044b\u0441\u043e\u043a\u043e\u0439 "
            "\u0438\u043b\u0438 \u043a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u043e\u0439 "
            f"\u0441\u0435\u0440\u044c\u0435\u0437\u043d\u043e\u0441\u0442\u0438: {severe_active_failures_count}."
        )
    elif active_failures_count > 0:
        level = RISK_MEDIUM
        factors.append(
            f"\u0415\u0441\u0442\u044c \u0430\u043a\u0442\u0438\u0432\u043d\u044b\u0435 "
            f"\u043e\u0442\u043a\u0430\u0437\u044b: {active_failures_count}."
        )
    elif any(marker in status_normalized for marker in ATTENTION_STATUS_MARKERS):
        level = RISK_MEDIUM
        factors.append(
            "\u0421\u0442\u0430\u0442\u0443\u0441 \u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0430 "
            "\u0443\u043a\u0430\u0437\u044b\u0432\u0430\u0435\u0442 \u043d\u0430 "
            "\u043d\u0435\u043e\u0431\u0445\u043e\u0434\u0438\u043c\u043e\u0441\u0442\u044c "
            "\u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0438 \u0438\u043b\u0438 "
            "\u043e\u0431\u0441\u043b\u0443\u0436\u0438\u0432\u0430\u043d\u0438\u044f."
        )
    else:
        level = RISK_LOW
        factors.append(
            "\u0410\u043a\u0442\u0438\u0432\u043d\u044b\u0445 \u043e\u0442\u043a\u0430\u0437\u043e\u0432 "
            "\u043f\u043e \u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0443 \u043d\u0435 "
            "\u043d\u0430\u0439\u0434\u0435\u043d\u043e."
        )

    if open_maintenance_count > 0:
        if level == RISK_LOW:
            level = RISK_MEDIUM
        factors.append(
            "\u0415\u0441\u0442\u044c \u043d\u0435\u0437\u0430\u0432\u0435\u0440\u0448\u0435\u043d\u043d\u044b\u0435 "
            f"\u043c\u0435\u0440\u043e\u043f\u0440\u0438\u044f\u0442\u0438\u044f \u0422\u041e: {open_maintenance_count}."
        )

    if telemetry_count > 0:
        factors.append(
            "\u0414\u043e\u0441\u0442\u0443\u043f\u043d\u0430 \u0442\u0435\u043b\u0435\u043c\u0435\u0442\u0440\u0438\u044f: "
            f"{telemetry_count} \u0437\u0430\u043f\u0438\u0441\u0435\u0439, "
            f"\u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 \u0446\u0438\u043a\u043b {latest_cycle_number}."
        )
    else:
        factors.append(
            "\u0422\u0435\u043b\u0435\u043c\u0435\u0442\u0440\u0438\u044f \u0434\u043b\u044f "
            "\u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0430 \u043f\u043e\u043a\u0430 "
            "\u043d\u0435 \u0437\u0430\u0433\u0440\u0443\u0436\u0435\u043d\u0430."
        )

    summary_by_level = {
        RISK_HIGH: (
            "\u0410\u0433\u0440\u0435\u0433\u0430\u0442 \u0442\u0440\u0435\u0431\u0443\u0435\u0442 "
            "\u043f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442\u043d\u043e\u0433\u043e "
            "\u0432\u043d\u0438\u043c\u0430\u043d\u0438\u044f: \u0435\u0441\u0442\u044c "
            "\u0441\u0435\u0440\u044c\u0435\u0437\u043d\u044b\u0435 \u0430\u043a\u0442\u0438\u0432\u043d\u044b\u0435 "
            "\u043f\u0440\u0438\u0437\u043d\u0430\u043a\u0438 \u043e\u0442\u043a\u0430\u0437\u0430."
        ),
        RISK_MEDIUM: (
            "\u0410\u0433\u0440\u0435\u0433\u0430\u0442 \u0442\u0440\u0435\u0431\u0443\u0435\u0442 "
            "\u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u044f \u0438 "
            "\u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0438 \u0441\u0432\u044f\u0437\u0430\u043d\u043d\u044b\u0445 "
            "\u0441\u043e\u0431\u044b\u0442\u0438\u0439 \u043e\u0431\u0441\u043b\u0443\u0436\u0438\u0432\u0430\u043d\u0438\u044f."
        ),
        RISK_LOW: (
            "\u041a\u0440\u0438\u0442\u0438\u0447\u043d\u044b\u0445 \u043f\u0440\u0438\u0437\u043d\u0430\u043a\u043e\u0432 "
            "\u043f\u043e \u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0443 \u0441\u0435\u0439\u0447\u0430\u0441 "
            "\u043d\u0435 \u0432\u0438\u0434\u043d\u043e."
        ),
    }
    return RiskSummaryContext(level=level, summary=summary_by_level[level], factors=factors)


def _active_failures_count_query(aggregate_id: int):
    return (
        select(func.count())
        .select_from(FailureEvent)
        .where(
            FailureEvent.aggregate_id == aggregate_id,
            or_(FailureEvent.status.is_(None), FailureEvent.status.notin_(FAILURE_CLOSED_STATUSES)),
        )
    )


def _severe_active_failures_count_query(aggregate_id: int):
    return (
        select(func.count())
        .select_from(FailureEvent)
        .where(
            FailureEvent.aggregate_id == aggregate_id,
            or_(FailureEvent.status.is_(None), FailureEvent.status.notin_(FAILURE_CLOSED_STATUSES)),
            FailureEvent.severity.in_(SEVERE_FAILURE_LEVELS),
        )
    )


def _open_maintenance_count_query(aggregate_id: int):
    return (
        select(func.count())
        .select_from(MaintenanceEvent)
        .where(
            MaintenanceEvent.aggregate_id == aggregate_id,
            or_(MaintenanceEvent.status.is_(None), MaintenanceEvent.status.notin_(MAINTENANCE_CLOSED_STATUSES)),
        )
    )
