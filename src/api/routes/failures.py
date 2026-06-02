from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import FailureEvent, MaintenanceEvent
from src.services.status_update_service import update_failure_event_status
from src.services.status_workflow import FAILURE_STATUSES, get_failure_next_statuses


router = APIRouter()


class FailureEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    failure_id: int
    aircraft_id: int
    aggregate_id: int | None
    flight_id: int | None
    failure_date: date
    failure_type: str
    severity: str | None
    flight_phase: str | None
    description: str | None
    status: str | None


class FailureMaintenanceRead(BaseModel):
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


class FailureStatusUpdate(BaseModel):
    status: str = Field(..., max_length=50)
    actor: str | None = Field(default=None, max_length=100)
    comment: str | None = Field(default=None, max_length=1000)


class StatusOptionRead(BaseModel):
    value: str


class FailureStatusActionRead(BaseModel):
    failure_id: int
    current_status: str | None
    allowed_next_statuses: list[str]
    can_update: bool


@router.get("", response_model=list[FailureEventRead])
def list_failures(
    aircraft_id: int | None = None,
    aggregate_id: int | None = None,
    flight_id: int | None = None,
    status: str | None = None,
    severity: str | None = None,
    flight_phase: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[FailureEvent]:
    query = (
        select(FailureEvent)
        .order_by(FailureEvent.failure_date.desc(), FailureEvent.failure_id)
        .offset(skip)
        .limit(limit)
    )

    if aircraft_id is not None:
        query = query.where(FailureEvent.aircraft_id == aircraft_id)
    if aggregate_id is not None:
        query = query.where(FailureEvent.aggregate_id == aggregate_id)
    if flight_id is not None:
        query = query.where(FailureEvent.flight_id == flight_id)
    if status:
        query = query.where(FailureEvent.status == status)
    if severity:
        query = query.where(FailureEvent.severity == severity)
    if flight_phase:
        query = query.where(FailureEvent.flight_phase == flight_phase)

    return list(db.scalars(query))


@router.get("/status-options", response_model=list[StatusOptionRead])
def list_failure_status_options() -> list[StatusOptionRead]:
    return [StatusOptionRead(value=status) for status in FAILURE_STATUSES]


@router.get("/{failure_id}", response_model=FailureEventRead)
def get_failure(failure_id: int, db: Session = Depends(get_db)) -> FailureEvent:
    failure = db.get(FailureEvent, failure_id)
    if failure is None:
        raise HTTPException(status_code=404, detail="Failure event not found")
    return failure


@router.get("/{failure_id}/status-actions", response_model=FailureStatusActionRead)
def get_failure_status_actions(failure_id: int, db: Session = Depends(get_db)) -> FailureStatusActionRead:
    failure = db.get(FailureEvent, failure_id)
    if failure is None:
        raise HTTPException(status_code=404, detail="Failure event not found")

    allowed_next_statuses = get_failure_next_statuses(failure.status)
    return FailureStatusActionRead(
        failure_id=failure.failure_id,
        current_status=failure.status,
        allowed_next_statuses=allowed_next_statuses,
        can_update=bool(allowed_next_statuses),
    )


@router.patch("/{failure_id}/status", response_model=FailureEventRead)
def update_failure_status(
    failure_id: int,
    request: FailureStatusUpdate,
    db: Session = Depends(get_db),
) -> FailureEvent:
    failure = db.get(FailureEvent, failure_id)
    if failure is None:
        raise HTTPException(status_code=404, detail="Failure event not found")

    try:
        update_failure_event_status(
            db,
            failure,
            status=request.status,
            actor=request.actor,
            comment=request.comment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    db.commit()
    db.refresh(failure)
    return failure


@router.get("/{failure_id}/maintenance", response_model=list[FailureMaintenanceRead])
def list_failure_maintenance(failure_id: int, db: Session = Depends(get_db)) -> list[MaintenanceEvent]:
    failure = db.get(FailureEvent, failure_id)
    if failure is None:
        raise HTTPException(status_code=404, detail="Failure event not found")

    query = (
        select(MaintenanceEvent)
        .where(MaintenanceEvent.failure_id == failure_id)
        .order_by(MaintenanceEvent.planned_date, MaintenanceEvent.maintenance_id)
    )
    return list(db.scalars(query))
