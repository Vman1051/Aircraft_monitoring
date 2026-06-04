from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import AuditLog


router = APIRouter()


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    audit_id: int
    entity_type: str
    entity_id: int
    action: str
    field_name: str | None
    old_value: str | None
    new_value: str | None
    actor_user_id: int | None
    actor: str | None
    comment: str | None
    details: dict[str, Any] | None
    created_at: datetime


@router.get("", response_model=list[AuditLogRead])
def list_audit_logs(
    entity_type: str | None = None,
    entity_id: int | None = None,
    action: str | None = None,
    actor: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[AuditLog]:
    query = (
        select(AuditLog)
        .order_by(AuditLog.created_at.desc(), AuditLog.audit_id.desc())
        .offset(skip)
        .limit(limit)
    )

    if entity_type:
        query = query.where(AuditLog.entity_type == entity_type)
    if entity_id is not None:
        query = query.where(AuditLog.entity_id == entity_id)
    if action:
        query = query.where(AuditLog.action == action)
    if actor:
        query = query.where(AuditLog.actor == actor)

    return list(db.scalars(query))


@router.get("/{audit_id}", response_model=AuditLogRead)
def get_audit_log(audit_id: int, db: Session = Depends(get_db)) -> AuditLog:
    audit_log = db.get(AuditLog, audit_id)
    if audit_log is None:
        raise HTTPException(status_code=404, detail="Audit log not found")
    return audit_log
