from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import MaintenanceEvent
from src.services.status_update_service import update_maintenance_event_status
from src.services.status_workflow import (
    MAINTENANCE_STATUSES,
    get_maintenance_next_statuses,
)


router = APIRouter()


class MaintenanceEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    maintenance_id: int
    aircraft_id: int
    aggregate_id: int | None
    failure_id: int | None
    maintenance_type: str
    maintenance_reason: str | None
    planned_date: date | None
    completed_date: date | None
    description: str | None
    result: str | None
    status: str | None


class MaintenanceStatusUpdate(BaseModel):
    status: str = Field(..., max_length=50)
    result: str | None = Field(default=None, max_length=2000)
    completed_date: date | None = None
    actor: str | None = Field(default=None, max_length=100)
    comment: str | None = Field(default=None, max_length=1000)


class StatusOptionRead(BaseModel):
    value: str


class MaintenanceStatusActionRead(BaseModel):
    maintenance_id: int
    current_status: str | None
    allowed_next_statuses: list[str]
    can_update: bool


@router.get("", response_model=list[MaintenanceEventRead])
def list_maintenance_events(
    aircraft_id: int | None = None,
    aggregate_id: int | None = None,
    failure_id: int | None = None,
    status: str | None = None,
    maintenance_type: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[MaintenanceEvent]:
    query = (
        select(MaintenanceEvent)
        .order_by(MaintenanceEvent.planned_date.desc(), MaintenanceEvent.maintenance_id)
        .offset(skip)
        .limit(limit)
    )

    if aircraft_id is not None:
        query = query.where(MaintenanceEvent.aircraft_id == aircraft_id)
    if aggregate_id is not None:
        query = query.where(MaintenanceEvent.aggregate_id == aggregate_id)
    if failure_id is not None:
        query = query.where(MaintenanceEvent.failure_id == failure_id)
    if status:
        query = query.where(MaintenanceEvent.status == status)
    if maintenance_type:
        query = query.where(MaintenanceEvent.maintenance_type == maintenance_type)

    return list(db.scalars(query))


@router.get("/status-options", response_model=list[StatusOptionRead])
def list_maintenance_status_options() -> list[StatusOptionRead]:
    return [StatusOptionRead(value=status) for status in MAINTENANCE_STATUSES]


@router.get("/{maintenance_id}", response_model=MaintenanceEventRead)
def get_maintenance_event(maintenance_id: int, db: Session = Depends(get_db)) -> MaintenanceEvent:
    maintenance_event = db.get(MaintenanceEvent, maintenance_id)
    if maintenance_event is None:
        raise HTTPException(status_code=404, detail="Maintenance event not found")
    return maintenance_event


@router.get("/{maintenance_id}/status-actions", response_model=MaintenanceStatusActionRead)
def get_maintenance_status_actions(
    maintenance_id: int,
    db: Session = Depends(get_db),
) -> MaintenanceStatusActionRead:
    maintenance_event = db.get(MaintenanceEvent, maintenance_id)
    if maintenance_event is None:
        raise HTTPException(status_code=404, detail="Maintenance event not found")

    allowed_next_statuses = get_maintenance_next_statuses(maintenance_event.status)
    return MaintenanceStatusActionRead(
        maintenance_id=maintenance_event.maintenance_id,
        current_status=maintenance_event.status,
        allowed_next_statuses=allowed_next_statuses,
        can_update=bool(allowed_next_statuses),
    )


@router.patch("/{maintenance_id}/status", response_model=MaintenanceEventRead)
def update_maintenance_status(
    maintenance_id: int,
    request: MaintenanceStatusUpdate,
    db: Session = Depends(get_db),
) -> MaintenanceEvent:
    maintenance_event = db.get(MaintenanceEvent, maintenance_id)
    if maintenance_event is None:
        raise HTTPException(status_code=404, detail="Maintenance event not found")

    try:
        update_maintenance_event_status(
            db,
            maintenance_event,
            status=request.status,
            result=request.result,
            completed_date=request.completed_date,
            actor=request.actor,
            comment=request.comment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    db.commit()
    db.refresh(maintenance_event)
    return maintenance_event
