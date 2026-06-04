from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from src.database.models import AuditLog


ACTION_STATUS_CHANGED = "status_changed"
ENTITY_FAILURE_EVENT = "failure_event"
ENTITY_MAINTENANCE_EVENT = "maintenance_event"


def create_audit_log(
    db: Session,
    *,
    entity_type: str,
    entity_id: int,
    action: str,
    field_name: str | None = None,
    old_value: Any = None,
    new_value: Any = None,
    actor_user_id: int | None = None,
    actor: str | None = None,
    comment: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    audit_log = AuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        field_name=field_name,
        old_value=_serialize_value(old_value),
        new_value=_serialize_value(new_value),
        actor_user_id=actor_user_id,
        actor=actor,
        comment=comment,
        details=_serialize_details(details),
    )
    db.add(audit_log)
    return audit_log


def _serialize_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, date | datetime):
        return value.isoformat()
    return str(value)


def _serialize_details(details: dict[str, Any] | None) -> dict[str, Any] | None:
    if details is None:
        return None
    return {key: _serialize_json_value(value) for key, value in details.items()}


def _serialize_json_value(value: Any) -> Any:
    if isinstance(value, date | datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {key: _serialize_json_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_serialize_json_value(item) for item in value]
    return value
