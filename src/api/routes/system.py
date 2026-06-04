from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.gigachat_client import gigachat_client
from src.database.connection import get_db
from src.database.models import (
    Aggregate,
    Aircraft,
    AiExplanation,
    AnalysisResult,
    AuditLog,
    FailureEvent,
    Flight,
    MaintenanceEvent,
    Task,
    TelemetryRecord,
    User,
)
from src.ml.artifact import DEFAULT_MODEL_PATH, DEGRADATION_MODEL_PATH
from src.ml.degradation_forecaster import get_degradation_model_identity
from src.ml.predictor import get_active_model_identity


router = APIRouter()

EXPECTED_TABLES = {
    "aircraft": Aircraft,
    "aggregates": Aggregate,
    "telemetry_records": TelemetryRecord,
    "flights": Flight,
    "failure_events": FailureEvent,
    "maintenance_events": MaintenanceEvent,
    "analysis_results": AnalysisResult,
    "audit_logs": AuditLog,
    "ai_explanations": AiExplanation,
    "tasks": Task,
    "users": User,
}


class ComponentStatus(BaseModel):
    status: str
    message: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class TableStatus(BaseModel):
    name: str
    exists: bool
    row_count: int | None = None


class SystemStatusRead(BaseModel):
    generated_at: datetime
    app_name: str
    app_version: str
    overall_status: str
    api: ComponentStatus
    database: ComponentStatus
    gigachat: ComponentStatus
    prediction_model: ComponentStatus
    degradation_model: ComponentStatus
    tables: list[TableStatus]
    counts: dict[str, int]
    latest_analysis_at: datetime | None
    latest_audit_at: datetime | None


@router.get("/status", response_model=SystemStatusRead)
def get_system_status(db: Session = Depends(get_db)) -> SystemStatusRead:
    database_status, tables, counts, latest_analysis_at, latest_audit_at = _build_database_status(db)
    gigachat_status = _build_gigachat_status()
    prediction_model_status = _build_prediction_model_status()
    degradation_model_status = _build_degradation_model_status()
    overall_status = _build_overall_status(
        database_status,
        gigachat_status,
        prediction_model_status,
        degradation_model_status,
        tables,
    )

    return SystemStatusRead(
        generated_at=datetime.utcnow(),
        app_name=settings.app_name,
        app_version=settings.app_version,
        overall_status=overall_status,
        api=ComponentStatus(status="ok", message="API is running"),
        database=database_status,
        gigachat=gigachat_status,
        prediction_model=prediction_model_status,
        degradation_model=degradation_model_status,
        tables=tables,
        counts=counts,
        latest_analysis_at=latest_analysis_at,
        latest_audit_at=latest_audit_at,
    )


def _build_database_status(
    db: Session,
) -> tuple[ComponentStatus, list[TableStatus], dict[str, int], datetime | None, datetime | None]:
    try:
        existing_tables = set(inspect(db.get_bind()).get_table_names())
        tables = [
            TableStatus(
                name=table_name,
                exists=table_name in existing_tables,
                row_count=(
                    _count_rows(db, model)
                    if table_name in existing_tables
                    else None
                ),
            )
            for table_name, model in EXPECTED_TABLES.items()
        ]
        missing_tables = [table.name for table in tables if not table.exists]
        counts = {
            table.name: table.row_count or 0
            for table in tables
            if table.exists
        }
        latest_analysis_at = (
            db.scalar(select(func.max(AnalysisResult.created_at)))
            if "analysis_results" in existing_tables
            else None
        )
        latest_audit_at = (
            db.scalar(select(func.max(AuditLog.created_at)))
            if "audit_logs" in existing_tables
            else None
        )

        if missing_tables:
            return (
                ComponentStatus(
                    status="degraded",
                    message="Some expected database tables are missing",
                    details={"missing_tables": missing_tables},
                ),
                tables,
                counts,
                latest_analysis_at,
                latest_audit_at,
            )
        return (
            ComponentStatus(status="ok", message="Database is reachable"),
            tables,
            counts,
            latest_analysis_at,
            latest_audit_at,
        )
    except SQLAlchemyError as exc:
        return (
            ComponentStatus(
                status="error",
                message="Database check failed",
                details={"error": str(exc)},
            ),
            [
                TableStatus(name=table_name, exists=False, row_count=None)
                for table_name in EXPECTED_TABLES
            ],
            {},
            None,
            None,
        )


def _build_gigachat_status() -> ComponentStatus:
    if gigachat_client.is_configured:
        return ComponentStatus(
            status="ok",
            message="GigaChat credentials are configured",
            details={"model": gigachat_client.model},
        )
    return ComponentStatus(
        status="degraded",
        message="GigaChat API key is not configured",
        details={"model": gigachat_client.model},
    )


def _build_prediction_model_status() -> ComponentStatus:
    model_name, model_version = get_active_model_identity()
    if DEFAULT_MODEL_PATH.exists():
        return ComponentStatus(
            status="ok",
            message="Sklearn FD001 prediction model is available",
            details={
                "model_name": model_name,
                "model_version": model_version,
                "artifact_path": str(DEFAULT_MODEL_PATH),
            },
        )

    return ComponentStatus(
        status="degraded",
        message="Sklearn model artifact is not trained; baseline fallback is active",
        details={
            "model_name": model_name,
            "model_version": model_version,
            "expected_artifact_path": str(DEFAULT_MODEL_PATH),
        },
    )


def _build_degradation_model_status() -> ComponentStatus:
    model_identity = get_degradation_model_identity()
    if DEGRADATION_MODEL_PATH.exists() and model_identity is not None:
        model_name, model_version = model_identity
        return ComponentStatus(
            status="ok",
            message="Sklearn FD001 degradation forecast model is available",
            details={
                "model_name": model_name,
                "model_version": model_version,
                "artifact_path": str(DEGRADATION_MODEL_PATH),
            },
        )

    return ComponentStatus(
        status="degraded",
        message="Sklearn degradation forecast model artifact is not trained",
        details={
            "expected_artifact_path": str(DEGRADATION_MODEL_PATH),
        },
    )


def _build_overall_status(
    database_status: ComponentStatus,
    gigachat_status: ComponentStatus,
    prediction_model_status: ComponentStatus,
    degradation_model_status: ComponentStatus,
    tables: list[TableStatus],
) -> str:
    if database_status.status == "error":
        return "error"
    if database_status.status == "degraded" or any(not table.exists for table in tables):
        return "degraded"
    if (
        gigachat_status.status == "degraded"
        or prediction_model_status.status == "degraded"
        or degradation_model_status.status == "degraded"
    ):
        return "degraded"
    return "ok"


def _count_rows(db: Session, model: type) -> int:
    return db.scalar(select(func.count()).select_from(model)) or 0
