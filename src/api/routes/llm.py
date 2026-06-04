from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.api.auth_dependencies import ROLE_OPERATOR, require_min_role
from src.core.gigachat_client import (
    GigaChatAPIError,
    GigaChatConfigurationError,
    gigachat_client,
)
from src.database.connection import get_db
from src.database.models import AiExplanation, User
from src.api.routes.operations import build_operation_alert_detail
from src.services.context_builder import (
    AggregateContextNotFoundError,
    FailureContextNotFoundError,
    build_aggregate_overview_context,
    build_failure_explanation_context,
)
from src.services.llm_prompts import (
    build_aggregate_explanation_prompt,
    build_failure_explanation_prompt,
    build_operation_alert_explanation_prompt,
)


router = APIRouter()


class AggregatePromptRead(BaseModel):
    aggregate_id: int
    risk_level: str
    prompt: str
    gigachat_configured: bool


class AggregateExplanationRequest(BaseModel):
    question: str | None = Field(default=None, max_length=1000)
    dry_run: bool = False
    include_prompt: bool = False


class AggregateExplanationResponse(BaseModel):
    aggregate_id: int
    risk_level: str
    answer: str | None
    prompt: str | None = None
    dry_run: bool
    gigachat_configured: bool


class FailurePromptRead(BaseModel):
    failure_id: int
    prompt: str
    gigachat_configured: bool


class FailureExplanationRequest(BaseModel):
    question: str | None = Field(default=None, max_length=1000)
    dry_run: bool = False
    include_prompt: bool = False


class FailureExplanationResponse(BaseModel):
    failure_id: int
    answer: str | None
    prompt: str | None = None
    dry_run: bool
    gigachat_configured: bool


class OperationAlertPromptRead(BaseModel):
    source_table: str
    source_id: int
    alert_type: str
    severity: str
    prompt: str
    gigachat_configured: bool


class OperationAlertExplanationRequest(BaseModel):
    question: str | None = Field(default=None, max_length=1000)
    dry_run: bool = False
    include_prompt: bool = False
    save_result: bool = True
    created_by: str | None = Field(default=None, max_length=100)


class OperationAlertExplanationResponse(BaseModel):
    ai_explanation_id: int | None = None
    source_table: str
    source_id: int
    alert_type: str
    severity: str
    answer: str | None
    prompt: str | None = None
    dry_run: bool
    gigachat_configured: bool


@router.get("/aggregates/{aggregate_id}/prompt", response_model=AggregatePromptRead)
def get_aggregate_prompt(aggregate_id: int, db: Session = Depends(get_db)) -> AggregatePromptRead:
    context = _get_aggregate_context_or_404(db, aggregate_id)
    prompt = build_aggregate_explanation_prompt(context)
    return AggregatePromptRead(
        aggregate_id=aggregate_id,
        risk_level=context.risk.level,
        prompt=prompt,
        gigachat_configured=gigachat_client.is_configured,
    )


@router.post("/aggregates/{aggregate_id}/explain", response_model=AggregateExplanationResponse)
def explain_aggregate(
    aggregate_id: int,
    request: AggregateExplanationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> AggregateExplanationResponse:
    context = _get_aggregate_context_or_404(db, aggregate_id)
    prompt = build_aggregate_explanation_prompt(context, question=request.question)

    if request.dry_run:
        return AggregateExplanationResponse(
            aggregate_id=aggregate_id,
            risk_level=context.risk.level,
            answer=None,
            prompt=prompt if request.include_prompt else None,
            dry_run=True,
            gigachat_configured=gigachat_client.is_configured,
        )

    try:
        answer = gigachat_client.explain(prompt)
    except GigaChatConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except GigaChatAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return AggregateExplanationResponse(
        aggregate_id=aggregate_id,
        risk_level=context.risk.level,
        answer=answer,
        prompt=prompt if request.include_prompt else None,
        dry_run=False,
        gigachat_configured=True,
    )


@router.get("/failures/{failure_id}/prompt", response_model=FailurePromptRead)
def get_failure_prompt(failure_id: int, db: Session = Depends(get_db)) -> FailurePromptRead:
    context = _get_failure_context_or_404(db, failure_id)
    prompt = build_failure_explanation_prompt(context)
    return FailurePromptRead(
        failure_id=failure_id,
        prompt=prompt,
        gigachat_configured=gigachat_client.is_configured,
    )


@router.post("/failures/{failure_id}/explain", response_model=FailureExplanationResponse)
def explain_failure(
    failure_id: int,
    request: FailureExplanationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> FailureExplanationResponse:
    context = _get_failure_context_or_404(db, failure_id)
    prompt = build_failure_explanation_prompt(context, question=request.question)

    if request.dry_run:
        return FailureExplanationResponse(
            failure_id=failure_id,
            answer=None,
            prompt=prompt if request.include_prompt else None,
            dry_run=True,
            gigachat_configured=gigachat_client.is_configured,
        )

    try:
        answer = gigachat_client.explain(prompt)
    except GigaChatConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except GigaChatAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return FailureExplanationResponse(
        failure_id=failure_id,
        answer=answer,
        prompt=prompt if request.include_prompt else None,
        dry_run=False,
        gigachat_configured=True,
    )


@router.get("/operations/alerts/{source_table}/{source_id}/prompt", response_model=OperationAlertPromptRead)
def get_operation_alert_prompt(
    source_table: str,
    source_id: int,
    db: Session = Depends(get_db),
) -> OperationAlertPromptRead:
    detail = build_operation_alert_detail(db, source_table, source_id)
    prompt = build_operation_alert_explanation_prompt(detail)
    return OperationAlertPromptRead(
        source_table=source_table,
        source_id=source_id,
        alert_type=detail.alert.alert_type,
        severity=detail.alert.severity,
        prompt=prompt,
        gigachat_configured=gigachat_client.is_configured,
    )


@router.post(
    "/operations/alerts/{source_table}/{source_id}/explain",
    response_model=OperationAlertExplanationResponse,
)
def explain_operation_alert(
    source_table: str,
    source_id: int,
    request: OperationAlertExplanationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> OperationAlertExplanationResponse:
    detail = build_operation_alert_detail(db, source_table, source_id)
    prompt = build_operation_alert_explanation_prompt(detail, question=request.question)

    if request.dry_run:
        return OperationAlertExplanationResponse(
            source_table=source_table,
            source_id=source_id,
            alert_type=detail.alert.alert_type,
            severity=detail.alert.severity,
            answer=None,
            prompt=prompt if request.include_prompt else None,
            dry_run=True,
            gigachat_configured=gigachat_client.is_configured,
        )

    try:
        answer = gigachat_client.explain(prompt)
    except GigaChatConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except GigaChatAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    ai_explanation_id = None
    if request.save_result:
        ai_explanation = AiExplanation(
            source_table=source_table,
            source_id=source_id,
            alert_type=detail.alert.alert_type,
            severity=detail.alert.severity,
            aircraft_id=detail.alert.aircraft_id,
            aggregate_id=detail.alert.aggregate_id,
            question=request.question,
            prompt=prompt,
            answer=answer,
            model_name=gigachat_client.model,
            created_by_user_id=current_user.user_id,
            created_by=current_user.full_name or current_user.username,
        )
        db.add(ai_explanation)
        db.commit()
        db.refresh(ai_explanation)
        ai_explanation_id = ai_explanation.ai_explanation_id

    return OperationAlertExplanationResponse(
        ai_explanation_id=ai_explanation_id,
        source_table=source_table,
        source_id=source_id,
        alert_type=detail.alert.alert_type,
        severity=detail.alert.severity,
        answer=answer,
        prompt=prompt if request.include_prompt else None,
        dry_run=False,
        gigachat_configured=True,
    )


def _get_aggregate_context_or_404(db: Session, aggregate_id: int):
    try:
        return build_aggregate_overview_context(db, aggregate_id)
    except AggregateContextNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _get_failure_context_or_404(db: Session, failure_id: int):
    try:
        return build_failure_explanation_context(db, failure_id)
    except FailureContextNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
