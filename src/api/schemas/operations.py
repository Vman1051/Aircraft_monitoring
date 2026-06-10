from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class OperationAlert(BaseModel):
    alert_type: str
    severity: str
    risk_score: int = 0
    risk_factors: list[str] = Field(default_factory=list)
    aircraft_id: int | None
    tail_number: str | None
    aggregate_id: int | None
    aggregate_serial_number: str | None
    source_table: str
    source_id: int
    title: str
    description: str
    created_at: str | None
    details: dict[str, Any] = Field(default_factory=dict)


class OperationSummary(BaseModel):
    generated_at: datetime
    overall_status: str
    overall_message: str
    aircraft_count: int
    active_aircraft_count: int
    aggregates_count: int
    telemetry_enabled_aggregates_count: int
    active_failures_count: int
    high_severity_failures_count: int
    active_maintenance_count: int
    latest_predictions_count: int
    prediction_attention_count: int
    critical_alerts_count: int
    warning_alerts_count: int
    info_alerts_count: int
    total_alerts_count: int


class OperationDashboard(BaseModel):
    summary: OperationSummary
    alerts: list[OperationAlert]


class OperationTimelineEvent(BaseModel):
    event_type: str
    severity: str
    event_date: str | None
    aircraft_id: int | None
    tail_number: str | None
    aggregate_id: int | None
    aggregate_serial_number: str | None
    source_table: str
    source_id: int
    title: str
    description: str
    details: dict[str, Any] = Field(default_factory=dict)


class OperationAvailableAction(BaseModel):
    action_type: str
    label: str
    target_status: str | None
    method: str
    endpoint: str
    requires_result: bool = False
    supports_comment: bool = True
    description: str


class OperationAlertDetail(BaseModel):
    alert: OperationAlert
    source: dict[str, Any]
    aircraft: dict[str, Any] | None
    aggregate: dict[str, Any] | None
    flight: dict[str, Any] | None
    failure: dict[str, Any] | None
    maintenance: dict[str, Any] | None
    latest_analysis_result: dict[str, Any] | None
    related_failures: list[dict[str, Any]]
    related_maintenance: list[dict[str, Any]]
    related_tasks: list[dict[str, Any]]
    timeline: list[OperationTimelineEvent]
    available_actions: list[OperationAvailableAction]
    recommended_actions: list[str]


class OperationActionExecuteRequest(BaseModel):
    action_type: str = Field(..., max_length=100)
    source_id: int = Field(..., ge=1)
    target_status: str = Field(..., max_length=50)
    actor: str | None = Field(default=None, max_length=100)
    comment: str | None = Field(default=None, max_length=1000)
    result: str | None = Field(default=None, max_length=2000)
    completed_date: date | None = None


class OperationActionExecuteResponse(BaseModel):
    action_type: str
    source_table: str
    source_id: int
    updated_entity: dict[str, Any]
    alert_detail: OperationAlertDetail
