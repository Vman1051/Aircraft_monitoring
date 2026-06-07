from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.api.auth_dependencies import ROLE_ADMIN, ROLE_OPERATOR, require_min_role, require_role
from src.database.connection import get_db
from src.database.models import Aircraft, FailureEvent, Flight, User
from src.services.audit_service import create_audit_log


router = APIRouter()


class FlightRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    flight_id: int
    aircraft_id: int
    flight_number: str | None
    departure_airport: str | None
    arrival_airport: str | None
    departure_time: datetime | None
    arrival_time: datetime | None
    flight_hours: Decimal | None
    weather_conditions: str | None
    status: str | None


class FlightCreate(BaseModel):
    aircraft_id: int
    flight_number: str | None = Field(default=None, max_length=20)
    departure_airport: str | None = Field(default=None, max_length=100)
    arrival_airport: str | None = Field(default=None, max_length=100)
    departure_time: datetime | None = None
    arrival_time: datetime | None = None
    flight_hours: Decimal | None = Field(default=None, ge=0)
    weather_conditions: str | None = Field(default=None, max_length=100)
    status: str | None = Field(default=None, max_length=50)


class FlightUpdate(BaseModel):
    aircraft_id: int | None = None
    flight_number: str | None = Field(default=None, max_length=20)
    departure_airport: str | None = Field(default=None, max_length=100)
    arrival_airport: str | None = Field(default=None, max_length=100)
    departure_time: datetime | None = None
    arrival_time: datetime | None = None
    flight_hours: Decimal | None = Field(default=None, ge=0)
    weather_conditions: str | None = Field(default=None, max_length=100)
    status: str | None = Field(default=None, max_length=50)


class FlightFailureRead(BaseModel):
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


@router.get("", response_model=list[FlightRead])
def list_flights(
    aircraft_id: int | None = None,
    status: str | None = None,
    departure_airport: str | None = None,
    arrival_airport: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[Flight]:
    query = (
        select(Flight)
        .order_by(Flight.departure_time.desc(), Flight.flight_id.desc())
        .offset(skip)
        .limit(limit)
    )

    if aircraft_id is not None:
        query = query.where(Flight.aircraft_id == aircraft_id)
    if status:
        query = query.where(Flight.status == status)
    if departure_airport:
        query = query.where(Flight.departure_airport == departure_airport)
    if arrival_airport:
        query = query.where(Flight.arrival_airport == arrival_airport)

    return list(db.scalars(query))


@router.post("", response_model=FlightRead, status_code=status.HTTP_201_CREATED)
def create_flight(
    request: FlightCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(ROLE_ADMIN)),
) -> Flight:
    _ensure_aircraft_exists(db, request.aircraft_id)

    flight = Flight(
        aircraft_id=request.aircraft_id,
        flight_number=_clean_optional(request.flight_number),
        departure_airport=_clean_optional(request.departure_airport),
        arrival_airport=_clean_optional(request.arrival_airport),
        departure_time=request.departure_time,
        arrival_time=request.arrival_time,
        flight_hours=request.flight_hours,
        weather_conditions=_clean_optional(request.weather_conditions),
        status=_clean_optional(request.status),
    )
    db.add(flight)
    db.flush()
    create_audit_log(
        db,
        entity_type="flight",
        entity_id=flight.flight_id,
        action="created",
        actor_user_id=current_user.user_id,
        actor=_actor_name(current_user),
        details={
            "flight_id": flight.flight_id,
            "aircraft_id": flight.aircraft_id,
            "flight_number": flight.flight_number,
        },
    )
    db.commit()
    db.refresh(flight)
    return flight


@router.get("/{flight_id}", response_model=FlightRead)
def get_flight(flight_id: int, db: Session = Depends(get_db)) -> Flight:
    flight = db.get(Flight, flight_id)
    if flight is None:
        raise HTTPException(status_code=404, detail="Flight not found")
    return flight


@router.patch("/{flight_id}", response_model=FlightRead)
def update_flight(
    flight_id: int,
    request: FlightUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> Flight:
    flight = db.get(Flight, flight_id)
    if flight is None:
        raise HTTPException(status_code=404, detail="Flight not found")

    changes = request.model_dump(exclude_unset=True)
    if "aircraft_id" in changes and changes["aircraft_id"] is not None:
        _ensure_aircraft_exists(db, changes["aircraft_id"])
    for field_name in ("flight_number", "departure_airport", "arrival_airport", "weather_conditions", "status"):
        if field_name in changes:
            changes[field_name] = _clean_optional(changes[field_name])

    changed_fields: dict[str, dict[str, object | None]] = {}
    for field_name, next_value in changes.items():
        old_value = getattr(flight, field_name)
        if old_value == next_value:
            continue
        setattr(flight, field_name, next_value)
        changed_fields[field_name] = {
            "old": _serialize_audit_value(old_value),
            "new": _serialize_audit_value(next_value),
        }

    if not changed_fields:
        return flight

    create_audit_log(
        db,
        entity_type="flight",
        entity_id=flight.flight_id,
        action="updated",
        actor_user_id=current_user.user_id,
        actor=_actor_name(current_user),
        details={
            "flight_id": flight.flight_id,
            "aircraft_id": flight.aircraft_id,
            "changed_fields": changed_fields,
        },
    )
    db.commit()
    db.refresh(flight)
    return flight


@router.delete("/{flight_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_flight(
    flight_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(ROLE_ADMIN)),
) -> None:
    flight = db.get(Flight, flight_id)
    if flight is None:
        raise HTTPException(status_code=404, detail="Flight not found")

    failures_count = db.scalar(
        select(func.count()).select_from(FailureEvent).where(FailureEvent.flight_id == flight_id)
    ) or 0
    if failures_count:
        raise HTTPException(
            status_code=409,
            detail="Flight has related failure events and cannot be deleted.",
        )

    create_audit_log(
        db,
        entity_type="flight",
        entity_id=flight.flight_id,
        action="deleted",
        actor_user_id=current_user.user_id,
        actor=_actor_name(current_user),
        details={
            "flight_id": flight.flight_id,
            "aircraft_id": flight.aircraft_id,
            "flight_number": flight.flight_number,
        },
    )
    db.delete(flight)
    db.commit()


@router.get("/{flight_id}/failures", response_model=list[FlightFailureRead])
def list_flight_failures(flight_id: int, db: Session = Depends(get_db)) -> list[FailureEvent]:
    flight = db.get(Flight, flight_id)
    if flight is None:
        raise HTTPException(status_code=404, detail="Flight not found")

    query = (
        select(FailureEvent)
        .where(FailureEvent.flight_id == flight_id)
        .order_by(FailureEvent.failure_date.desc(), FailureEvent.failure_id.desc())
    )
    return list(db.scalars(query))


def _ensure_aircraft_exists(db: Session, aircraft_id: int) -> Aircraft:
    aircraft = db.get(Aircraft, aircraft_id)
    if aircraft is None:
        raise HTTPException(status_code=404, detail="Aircraft not found")
    return aircraft


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _serialize_audit_value(value: object | None) -> object | None:
    if isinstance(value, (datetime, date, Decimal)):
        return str(value)
    return value


def _actor_name(user: User) -> str:
    return user.full_name or user.username
