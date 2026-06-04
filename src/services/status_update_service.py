from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from src.database.models import FailureEvent, MaintenanceEvent
from src.services.audit_service import (
    ACTION_STATUS_CHANGED,
    ENTITY_FAILURE_EVENT,
    ENTITY_MAINTENANCE_EVENT,
    create_audit_log,
)
from src.services.status_workflow import (
    MAINTENANCE_STATUS_COMPLETED,
    validate_failure_transition,
    validate_maintenance_transition,
)


def update_failure_event_status(
    db: Session,
    failure: FailureEvent,
    *,
    status: str,
    actor_user_id: int | None = None,
    actor: str | None = None,
    comment: str | None = None,
) -> FailureEvent:
    validate_failure_transition(failure.status, status)

    old_status = failure.status
    failure.status = status
    create_audit_log(
        db,
        entity_type=ENTITY_FAILURE_EVENT,
        entity_id=failure.failure_id,
        action=ACTION_STATUS_CHANGED,
        field_name="status",
        old_value=old_status,
        new_value=status,
        actor_user_id=actor_user_id,
        actor=actor,
        comment=comment,
        details={
            "aircraft_id": failure.aircraft_id,
            "aggregate_id": failure.aggregate_id,
            "flight_id": failure.flight_id,
            "failure_type": failure.failure_type,
            "severity": failure.severity,
        },
    )
    db.add(failure)
    return failure


def update_maintenance_event_status(
    db: Session,
    maintenance_event: MaintenanceEvent,
    *,
    status: str,
    result: str | None = None,
    completed_date: date | None = None,
    actor_user_id: int | None = None,
    actor: str | None = None,
    comment: str | None = None,
) -> MaintenanceEvent:
    validate_maintenance_transition(maintenance_event.status, status)

    cleaned_result = result.strip() if result is not None else None
    if result is not None and not cleaned_result:
        raise ValueError("result cannot be empty")
    if completed_date is not None and status != MAINTENANCE_STATUS_COMPLETED:
        raise ValueError("completed_date can be set only when maintenance status is completed")
    if status == MAINTENANCE_STATUS_COMPLETED and not (cleaned_result or maintenance_event.result):
        raise ValueError("result is required when maintenance status is completed")

    old_status = maintenance_event.status
    old_result = maintenance_event.result
    old_completed_date = maintenance_event.completed_date

    maintenance_event.status = status
    if cleaned_result is not None:
        maintenance_event.result = cleaned_result
    if status == MAINTENANCE_STATUS_COMPLETED and (
        maintenance_event.completed_date is None or completed_date is not None
    ):
        maintenance_event.completed_date = completed_date or date.today()

    if (
        old_status == maintenance_event.status
        and old_result == maintenance_event.result
        and old_completed_date == maintenance_event.completed_date
    ):
        return maintenance_event

    create_audit_log(
        db,
        entity_type=ENTITY_MAINTENANCE_EVENT,
        entity_id=maintenance_event.maintenance_id,
        action=ACTION_STATUS_CHANGED,
        field_name="status",
        old_value=old_status,
        new_value=status,
        actor_user_id=actor_user_id,
        actor=actor,
        comment=comment,
        details={
            "aircraft_id": maintenance_event.aircraft_id,
            "aggregate_id": maintenance_event.aggregate_id,
            "failure_id": maintenance_event.failure_id,
            "maintenance_type": maintenance_event.maintenance_type,
            "old_result": old_result,
            "new_result": maintenance_event.result,
            "old_completed_date": old_completed_date,
            "new_completed_date": maintenance_event.completed_date,
        },
    )
    db.add(maintenance_event)
    return maintenance_event
