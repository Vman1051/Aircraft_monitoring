from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import FailureEvent, Flight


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


@router.get("/{flight_id}", response_model=FlightRead)
def get_flight(flight_id: int, db: Session = Depends(get_db)) -> Flight:
    flight = db.get(Flight, flight_id)
    if flight is None:
        raise HTTPException(status_code=404, detail="Flight not found")
    return flight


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
