from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""


class Aircraft(Base):
    __tablename__ = "aircraft"

    aircraft_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tail_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    manufacturer: Mapped[str | None] = mapped_column(String(100), nullable=True)
    aircraft_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    year_of_manufacture: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)

    aggregates: Mapped[list[Aggregate]] = relationship(back_populates="aircraft")
    flights: Mapped[list[Flight]] = relationship(back_populates="aircraft")
    maintenance_events: Mapped[list[MaintenanceEvent]] = relationship(back_populates="aircraft")
    failure_events: Mapped[list[FailureEvent]] = relationship(back_populates="aircraft")
    ai_explanations: Mapped[list[AiExplanation]] = relationship(back_populates="aircraft")
    tasks: Mapped[list[Task]] = relationship(back_populates="aircraft")


class Aggregate(Base):
    __tablename__ = "aggregates"

    aggregate_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    aircraft_id: Mapped[int] = mapped_column(ForeignKey("aircraft.aircraft_id"), nullable=False)
    serial_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    position: Mapped[str | None] = mapped_column(String(50), nullable=True)
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    manufacturer: Mapped[str | None] = mapped_column(String(100), nullable=True)
    installation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    total_cycles: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source_unit_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    aggregate_type: Mapped[str] = mapped_column(String(100), nullable=False)

    aircraft: Mapped[Aircraft] = relationship(back_populates="aggregates")
    telemetry_records: Mapped[list[TelemetryRecord]] = relationship(back_populates="aggregate")
    maintenance_events: Mapped[list[MaintenanceEvent]] = relationship(back_populates="aggregate")
    failure_events: Mapped[list[FailureEvent]] = relationship(back_populates="aggregate")
    analysis_results: Mapped[list[AnalysisResult]] = relationship(back_populates="aggregate")
    ai_explanations: Mapped[list[AiExplanation]] = relationship(back_populates="aggregate")
    tasks: Mapped[list[Task]] = relationship(back_populates="aggregate")


class TelemetryRecord(Base):
    __tablename__ = "telemetry_records"

    telemetry_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    aggregate_id: Mapped[int] = mapped_column(ForeignKey("aggregates.aggregate_id"), nullable=False)
    cycle_number: Mapped[int] = mapped_column(Integer, nullable=False)
    operational_setting_1: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    operational_setting_2: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    operational_setting_3: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_1: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_2: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_3: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_4: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_5: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_6: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_7: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_8: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_9: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_10: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_11: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_12: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_13: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_14: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_15: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_16: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_17: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_18: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_19: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_20: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sensor_21: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)

    aggregate: Mapped[Aggregate] = relationship(back_populates="telemetry_records")
    analysis_results: Mapped[list[AnalysisResult]] = relationship(back_populates="telemetry_record")


class Flight(Base):
    __tablename__ = "flights"

    flight_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    aircraft_id: Mapped[int] = mapped_column(ForeignKey("aircraft.aircraft_id"), nullable=False)
    flight_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    departure_airport: Mapped[str | None] = mapped_column(String(100), nullable=True)
    arrival_airport: Mapped[str | None] = mapped_column(String(100), nullable=True)
    departure_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    arrival_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    flight_hours: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    weather_conditions: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)

    aircraft: Mapped[Aircraft] = relationship(back_populates="flights")
    failure_events: Mapped[list[FailureEvent]] = relationship(back_populates="flight")


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    full_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), default="viewer", nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="actor_user")
    created_ai_explanations: Mapped[list["AiExplanation"]] = relationship(back_populates="created_by_user")
    created_tasks: Mapped[list["Task"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Task.created_by_user_id",
    )
    assigned_tasks: Mapped[list["Task"]] = relationship(
        back_populates="assigned_user",
        foreign_keys="Task.assigned_user_id",
    )


class MaintenanceEvent(Base):
    __tablename__ = "maintenance_events"

    maintenance_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    aircraft_id: Mapped[int] = mapped_column(ForeignKey("aircraft.aircraft_id"), nullable=False)
    aggregate_id: Mapped[int | None] = mapped_column(ForeignKey("aggregates.aggregate_id"), nullable=True)
    failure_id: Mapped[int | None] = mapped_column(ForeignKey("failure_events.failure_id"), nullable=True)
    maintenance_type: Mapped[str] = mapped_column(String(100), nullable=False)
    maintenance_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    planned_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    completed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    result: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)

    aircraft: Mapped[Aircraft] = relationship(back_populates="maintenance_events")
    aggregate: Mapped[Aggregate | None] = relationship(back_populates="maintenance_events")
    failure_event: Mapped[FailureEvent | None] = relationship(back_populates="maintenance_events")


class FailureEvent(Base):
    __tablename__ = "failure_events"

    failure_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    aircraft_id: Mapped[int] = mapped_column(ForeignKey("aircraft.aircraft_id"), nullable=False)
    aggregate_id: Mapped[int | None] = mapped_column(ForeignKey("aggregates.aggregate_id"), nullable=True)
    flight_id: Mapped[int | None] = mapped_column(ForeignKey("flights.flight_id"), nullable=True)
    failure_date: Mapped[date] = mapped_column(Date, nullable=False)
    failure_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str | None] = mapped_column(String(50), nullable=True)
    flight_phase: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)

    aircraft: Mapped[Aircraft] = relationship(back_populates="failure_events")
    aggregate: Mapped[Aggregate | None] = relationship(back_populates="failure_events")
    flight: Mapped[Flight | None] = relationship(back_populates="failure_events")
    maintenance_events: Mapped[list[MaintenanceEvent]] = relationship(back_populates="failure_event")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    analysis_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    aggregate_id: Mapped[int] = mapped_column(
        ForeignKey("aggregates.aggregate_id", ondelete="CASCADE"),
        nullable=False,
    )
    telemetry_id: Mapped[int | None] = mapped_column(
        ForeignKey("telemetry_records.telemetry_id", ondelete="SET NULL"),
        nullable=True,
    )
    cycle_number: Mapped[int] = mapped_column(Integer, nullable=False)
    predicted_rul: Mapped[int] = mapped_column(Integer, nullable=False)
    prediction_error: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rul_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    anomaly_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    anomaly_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    aggregate: Mapped[Aggregate] = relationship(back_populates="analysis_results")
    telemetry_record: Mapped[TelemetryRecord | None] = relationship(back_populates="analysis_results")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    audit_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    field_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    old_value: Mapped[str | None] = mapped_column(String(500), nullable=True)
    new_value: Mapped[str | None] = mapped_column(String(500), nullable=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"), nullable=True, index=True)
    actor: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    actor_user: Mapped[User | None] = relationship(back_populates="audit_logs")


class AiExplanation(Base):
    __tablename__ = "ai_explanations"

    ai_explanation_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_table: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    alert_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    severity: Mapped[str | None] = mapped_column(String(50), nullable=True)
    aircraft_id: Mapped[int | None] = mapped_column(ForeignKey("aircraft.aircraft_id"), nullable=True, index=True)
    aggregate_id: Mapped[int | None] = mapped_column(ForeignKey("aggregates.aggregate_id"), nullable=True, index=True)
    question: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"), nullable=True, index=True)
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    aircraft: Mapped[Aircraft | None] = relationship(back_populates="ai_explanations")
    aggregate: Mapped[Aggregate | None] = relationship(back_populates="ai_explanations")
    created_by_user: Mapped[User | None] = relationship(back_populates="created_ai_explanations")
    tasks: Mapped[list[Task]] = relationship(back_populates="ai_explanation")


class Task(Base):
    __tablename__ = "tasks"

    task_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_table: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    ai_explanation_id: Mapped[int | None] = mapped_column(
        ForeignKey("ai_explanations.ai_explanation_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    aircraft_id: Mapped[int | None] = mapped_column(ForeignKey("aircraft.aircraft_id"), nullable=True, index=True)
    aggregate_id: Mapped[int | None] = mapped_column(ForeignKey("aggregates.aggregate_id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(50), default="Средний", nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="Открыта", nullable=False, index=True)
    assigned_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"), nullable=True, index=True)
    assigned_to: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"), nullable=True, index=True)
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    completion_result: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_resolution: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    ai_explanation: Mapped[AiExplanation | None] = relationship(back_populates="tasks")
    aircraft: Mapped[Aircraft | None] = relationship(back_populates="tasks")
    aggregate: Mapped[Aggregate | None] = relationship(back_populates="tasks")
    assigned_user: Mapped[User | None] = relationship(
        back_populates="assigned_tasks",
        foreign_keys=[assigned_user_id],
    )
    created_by_user: Mapped[User | None] = relationship(
        back_populates="created_tasks",
        foreign_keys=[created_by_user_id],
    )
