from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.api.auth_dependencies import ROLE_ADMIN, ROLE_OPERATOR, require_min_role, require_role
from src.database.connection import get_db
from src.database.models import Aggregate, Aircraft, FailureEvent, Flight, MaintenanceEvent, User
from src.services.audit_service import create_audit_log


router = APIRouter()


class AircraftRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    aircraft_id: int
    tail_number: str
    model: str
    manufacturer: str | None
    aircraft_type: str | None
    year_of_manufacture: int | None
    status: str | None


class AircraftCreate(BaseModel):
    tail_number: str = Field(..., min_length=2, max_length=20)
    model: str = Field(..., min_length=2, max_length=100)
    manufacturer: str | None = Field(default=None, max_length=100)
    aircraft_type: str | None = Field(default=None, max_length=50)
    year_of_manufacture: int | None = Field(default=None, ge=1900, le=2100)
    status: str | None = Field(default=None, max_length=50)


class AircraftUpdate(BaseModel):
    tail_number: str | None = Field(default=None, min_length=2, max_length=20)
    model: str | None = Field(default=None, min_length=2, max_length=100)
    manufacturer: str | None = Field(default=None, max_length=100)
    aircraft_type: str | None = Field(default=None, max_length=50)
    year_of_manufacture: int | None = Field(default=None, ge=1900, le=2100)
    status: str | None = Field(default=None, max_length=50)


class StatusCount(BaseModel):
    status: str | None
    count: int


class AggregateTypeCount(BaseModel):
    aggregate_type: str
    count: int


class FailurePreview(BaseModel):
    failure_id: int
    aggregate_id: int | None
    flight_id: int | None
    flight_number: str | None
    serial_number: str | None
    aggregate_type: str | None
    failure_date: date
    failure_type: str
    severity: str | None
    flight_phase: str | None
    status: str | None


class MaintenancePreview(BaseModel):
    maintenance_id: int
    aggregate_id: int | None
    failure_id: int | None
    serial_number: str | None
    aggregate_type: str | None
    maintenance_type: str
    planned_date: date | None
    status: str | None


class AircraftOverview(BaseModel):
    aircraft: AircraftRead
    aggregates_count: int
    failures_count: int
    maintenance_count: int
    aggregate_statuses: list[StatusCount]
    aggregate_types: list[AggregateTypeCount]
    recent_failures: list[FailurePreview]
    upcoming_maintenance: list[MaintenancePreview]


@router.get("", response_model=list[AircraftRead])
def list_aircraft(
    status: str | None = None,
    aircraft_type: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[Aircraft]:
    query = select(Aircraft).order_by(Aircraft.aircraft_id).offset(skip).limit(limit)

    if status:
        query = query.where(Aircraft.status == status)
    if aircraft_type:
        query = query.where(Aircraft.aircraft_type == aircraft_type)

    return list(db.scalars(query))


@router.post("", response_model=AircraftRead, status_code=status.HTTP_201_CREATED)
def create_aircraft(
    request: AircraftCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(ROLE_ADMIN)),
) -> Aircraft:
    tail_number = _clean_required(request.tail_number)
    if _get_aircraft_by_tail_number(db, tail_number) is not None:
        raise HTTPException(status_code=409, detail="Aircraft tail number already exists")

    aircraft = Aircraft(
        tail_number=tail_number,
        model=_clean_required(request.model),
        manufacturer=_clean_optional(request.manufacturer),
        aircraft_type=_clean_optional(request.aircraft_type),
        year_of_manufacture=request.year_of_manufacture,
        status=_clean_optional(request.status),
    )
    db.add(aircraft)
    db.flush()
    create_audit_log(
        db,
        entity_type="aircraft",
        entity_id=aircraft.aircraft_id,
        action="created",
        actor_user_id=current_user.user_id,
        actor=_actor_name(current_user),
        details={
            "aircraft_id": aircraft.aircraft_id,
            "tail_number": aircraft.tail_number,
            "model": aircraft.model,
        },
    )
    db.commit()
    db.refresh(aircraft)
    return aircraft


@router.get("/{aircraft_id}/overview", response_model=AircraftOverview)
def get_aircraft_overview(aircraft_id: int, db: Session = Depends(get_db)) -> AircraftOverview:
    aircraft = db.get(Aircraft, aircraft_id)
    if aircraft is None:
        raise HTTPException(status_code=404, detail="Aircraft not found")

    aggregates_count = db.scalar(
        select(func.count()).select_from(Aggregate).where(Aggregate.aircraft_id == aircraft_id)
    )
    failures_count = db.scalar(
        select(func.count()).select_from(FailureEvent).where(FailureEvent.aircraft_id == aircraft_id)
    )
    maintenance_count = db.scalar(
        select(func.count()).select_from(MaintenanceEvent).where(MaintenanceEvent.aircraft_id == aircraft_id)
    )

    aggregate_status_rows = db.execute(
        select(Aggregate.status, func.count())
        .where(Aggregate.aircraft_id == aircraft_id)
        .group_by(Aggregate.status)
        .order_by(Aggregate.status)
    ).all()
    aggregate_type_rows = db.execute(
        select(Aggregate.aggregate_type, func.count())
        .where(Aggregate.aircraft_id == aircraft_id)
        .group_by(Aggregate.aggregate_type)
        .order_by(Aggregate.aggregate_type)
    ).all()

    recent_failures = db.execute(
        select(FailureEvent, Aggregate.serial_number, Aggregate.aggregate_type, Flight.flight_number)
        .join(Aggregate, Aggregate.aggregate_id == FailureEvent.aggregate_id, isouter=True)
        .join(Flight, Flight.flight_id == FailureEvent.flight_id, isouter=True)
        .where(FailureEvent.aircraft_id == aircraft_id)
        .order_by(FailureEvent.failure_date.desc(), FailureEvent.failure_id.desc())
        .limit(5)
    ).all()
    upcoming_maintenance = db.execute(
        select(MaintenanceEvent, Aggregate.serial_number, Aggregate.aggregate_type)
        .join(Aggregate, Aggregate.aggregate_id == MaintenanceEvent.aggregate_id, isouter=True)
        .where(MaintenanceEvent.aircraft_id == aircraft_id)
        .order_by(MaintenanceEvent.planned_date, MaintenanceEvent.maintenance_id)
        .limit(5)
    ).all()

    return AircraftOverview(
        aircraft=AircraftRead.model_validate(aircraft),
        aggregates_count=aggregates_count or 0,
        failures_count=failures_count or 0,
        maintenance_count=maintenance_count or 0,
        aggregate_statuses=[
            StatusCount(status=status, count=count) for status, count in aggregate_status_rows
        ],
        aggregate_types=[
            AggregateTypeCount(aggregate_type=aggregate_type, count=count)
            for aggregate_type, count in aggregate_type_rows
        ],
        recent_failures=[
            FailurePreview(
                failure_id=failure.failure_id,
                aggregate_id=failure.aggregate_id,
                flight_id=failure.flight_id,
                flight_number=flight_number,
                serial_number=serial_number,
                aggregate_type=aggregate_type,
                failure_date=failure.failure_date,
                failure_type=failure.failure_type,
                severity=failure.severity,
                flight_phase=failure.flight_phase,
                status=failure.status,
            )
            for failure, serial_number, aggregate_type, flight_number in recent_failures
        ],
        upcoming_maintenance=[
            MaintenancePreview(
                maintenance_id=maintenance.maintenance_id,
                aggregate_id=maintenance.aggregate_id,
                failure_id=maintenance.failure_id,
                serial_number=serial_number,
                aggregate_type=aggregate_type,
                maintenance_type=maintenance.maintenance_type,
                planned_date=maintenance.planned_date,
                status=maintenance.status,
            )
            for maintenance, serial_number, aggregate_type in upcoming_maintenance
        ],
    )


@router.get("/{aircraft_id}", response_model=AircraftRead)
def get_aircraft(aircraft_id: int, db: Session = Depends(get_db)) -> Aircraft:
    aircraft = db.get(Aircraft, aircraft_id)
    if aircraft is None:
        raise HTTPException(status_code=404, detail="Aircraft not found")
    return aircraft


@router.patch("/{aircraft_id}", response_model=AircraftRead)
def update_aircraft(
    aircraft_id: int,
    request: AircraftUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> Aircraft:
    aircraft = db.get(Aircraft, aircraft_id)
    if aircraft is None:
        raise HTTPException(status_code=404, detail="Aircraft not found")

    changes = request.model_dump(exclude_unset=True)
    if "tail_number" in changes:
        tail_number = _clean_required(changes["tail_number"])
        duplicate = _get_aircraft_by_tail_number(db, tail_number)
        if duplicate is not None and duplicate.aircraft_id != aircraft_id:
            raise HTTPException(status_code=409, detail="Aircraft tail number already exists")
        changes["tail_number"] = tail_number
    if "model" in changes:
        changes["model"] = _clean_required(changes["model"])
    for field_name in ("manufacturer", "aircraft_type", "status"):
        if field_name in changes:
            changes[field_name] = _clean_optional(changes[field_name])

    changed_fields: dict[str, dict[str, object | None]] = {}
    for field_name, next_value in changes.items():
        old_value = getattr(aircraft, field_name)
        if old_value == next_value:
            continue
        setattr(aircraft, field_name, next_value)
        changed_fields[field_name] = {
            "old": old_value,
            "new": next_value,
        }

    if not changed_fields:
        return aircraft

    create_audit_log(
        db,
        entity_type="aircraft",
        entity_id=aircraft.aircraft_id,
        action="updated",
        actor_user_id=current_user.user_id,
        actor=_actor_name(current_user),
        details={
            "aircraft_id": aircraft.aircraft_id,
            "tail_number": aircraft.tail_number,
            "changed_fields": changed_fields,
        },
    )
    db.commit()
    db.refresh(aircraft)
    return aircraft


@router.delete("/{aircraft_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_aircraft(
    aircraft_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(ROLE_ADMIN)),
) -> None:
    aircraft = db.get(Aircraft, aircraft_id)
    if aircraft is None:
        raise HTTPException(status_code=404, detail="Aircraft not found")

    dependencies = _aircraft_dependency_counts(db, aircraft_id)
    if any(dependencies.values()):
        raise HTTPException(
            status_code=409,
            detail=(
                "Aircraft has related records and cannot be deleted. "
                "Change its status instead or remove related records first."
            ),
        )

    create_audit_log(
        db,
        entity_type="aircraft",
        entity_id=aircraft.aircraft_id,
        action="deleted",
        actor_user_id=current_user.user_id,
        actor=_actor_name(current_user),
        details={
            "aircraft_id": aircraft.aircraft_id,
            "tail_number": aircraft.tail_number,
            "model": aircraft.model,
        },
    )
    db.delete(aircraft)
    db.commit()


def _get_aircraft_by_tail_number(db: Session, tail_number: str) -> Aircraft | None:
    return db.scalar(select(Aircraft).where(Aircraft.tail_number == tail_number))


def _aircraft_dependency_counts(db: Session, aircraft_id: int) -> dict[str, int]:
    return {
        "aggregates": db.scalar(
            select(func.count()).select_from(Aggregate).where(Aggregate.aircraft_id == aircraft_id)
        ) or 0,
        "flights": db.scalar(
            select(func.count()).select_from(Flight).where(Flight.aircraft_id == aircraft_id)
        ) or 0,
        "failure_events": db.scalar(
            select(func.count()).select_from(FailureEvent).where(FailureEvent.aircraft_id == aircraft_id)
        ) or 0,
        "maintenance_events": db.scalar(
            select(func.count()).select_from(MaintenanceEvent).where(MaintenanceEvent.aircraft_id == aircraft_id)
        ) or 0,
    }


def _clean_required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Required text field cannot be empty")
    return cleaned


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _actor_name(user: User) -> str:
    return user.full_name or user.username
