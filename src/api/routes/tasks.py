from __future__ import annotations

from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth_dependencies import ROLE_OPERATOR, require_min_role
from src.api.routes.operations import build_operation_alert_detail
from src.database.connection import get_db
from src.database.models import AiExplanation, FailureEvent, Task, User
from src.services.audit_service import create_audit_log
from src.services.status_update_service import update_failure_event_status
from src.services.status_workflow import FAILURE_STATUS_CLOSED


router = APIRouter()

TASK_STATUS_OPEN = "Открыта"
TASK_STATUS_IN_PROGRESS = "В работе"
TASK_STATUS_DONE = "Выполнена"
TASK_STATUS_CANCELLED = "Отменена"
TASK_STATUSES = (TASK_STATUS_OPEN, TASK_STATUS_IN_PROGRESS, TASK_STATUS_DONE, TASK_STATUS_CANCELLED)
TASK_PRIORITIES = ("Низкий", "Средний", "Высокий", "Критический")
SOURCE_RESOLUTION_TASK_ONLY = "task_only"
SOURCE_RESOLUTION_CLOSE_FAILURE = "close_failure"
SOURCE_RESOLUTIONS = (SOURCE_RESOLUTION_TASK_ONLY, SOURCE_RESOLUTION_CLOSE_FAILURE)


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    task_id: int
    source_table: str
    source_id: int
    ai_explanation_id: int | None
    aircraft_id: int | None
    aggregate_id: int | None
    title: str
    description: str | None
    priority: str
    status: str
    assigned_user_id: int | None
    assigned_to: str | None
    created_by_user_id: int | None
    created_by: str | None
    due_date: date | None
    completion_result: str | None
    source_resolution: str | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TaskCreate(BaseModel):
    source_table: str = Field(..., max_length=100)
    source_id: int = Field(..., ge=1)
    ai_explanation_id: int | None = Field(default=None, ge=1)
    title: str = Field(..., min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    priority: str = Field(default="Средний", max_length=50)
    assigned_to: str | None = Field(default=None, max_length=100)
    created_by: str | None = Field(default=None, max_length=100)
    due_date: date | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    priority: str | None = Field(default=None, max_length=50)
    status: str | None = Field(default=None, max_length=50)
    assigned_to: str | None = Field(default=None, max_length=100)
    due_date: date | None = None
    actor: str | None = Field(default=None, max_length=100)
    comment: str | None = Field(default=None, max_length=1000)


class TaskComplete(BaseModel):
    result: str = Field(..., min_length=3, max_length=4000)
    source_resolution: str = Field(default=SOURCE_RESOLUTION_TASK_ONLY, max_length=100)
    actor: str | None = Field(default=None, max_length=100)
    comment: str | None = Field(default=None, max_length=1000)


class TaskCompleteResponse(BaseModel):
    task: TaskRead
    source_table: str
    source_id: int
    source_resolution: str
    source_updated: dict[str, Any] | None = None


@router.get("", response_model=list[TaskRead])
def list_tasks(
    status: str | None = None,
    priority: str | None = None,
    source_table: str | None = None,
    source_id: int | None = None,
    aircraft_id: int | None = None,
    aggregate_id: int | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[Task]:
    query = (
        select(Task)
        .order_by(Task.created_at.desc(), Task.task_id.desc())
        .offset(skip)
        .limit(limit)
    )

    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    if source_table:
        query = query.where(Task.source_table == source_table)
    if source_id is not None:
        query = query.where(Task.source_id == source_id)
    if aircraft_id is not None:
        query = query.where(Task.aircraft_id == aircraft_id)
    if aggregate_id is not None:
        query = query.where(Task.aggregate_id == aggregate_id)

    return list(db.scalars(query))


@router.post("", response_model=TaskRead, status_code=201)
def create_task(
    request: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> Task:
    _validate_priority(request.priority)
    detail = build_operation_alert_detail(db, request.source_table, request.source_id)
    ai_explanation = _get_ai_explanation_or_none(db, request.ai_explanation_id)
    assigned_user = _get_user_by_username_or_none(db, request.assigned_to)

    task = Task(
        source_table=request.source_table,
        source_id=request.source_id,
        ai_explanation_id=ai_explanation.ai_explanation_id if ai_explanation else None,
        aircraft_id=detail.alert.aircraft_id,
        aggregate_id=detail.alert.aggregate_id,
        title=request.title.strip(),
        description=_clean_optional(request.description),
        priority=request.priority,
        status=TASK_STATUS_OPEN,
        assigned_user_id=assigned_user.user_id if assigned_user else None,
        assigned_to=_clean_optional(request.assigned_to),
        created_by_user_id=current_user.user_id,
        created_by=_actor_name(current_user),
        due_date=request.due_date,
    )
    db.add(task)
    db.flush()
    create_audit_log(
        db,
        entity_type="task",
        entity_id=task.task_id,
        action="created",
        actor_user_id=current_user.user_id,
        actor=task.created_by,
        details=_task_audit_details(task),
    )
    db.commit()
    db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, db: Session = Depends(get_db)) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/complete", response_model=TaskCompleteResponse)
def complete_task(
    task_id: int,
    request: TaskComplete,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> TaskCompleteResponse:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status == TASK_STATUS_CANCELLED:
        raise HTTPException(status_code=422, detail="Cancelled task cannot be completed")
    if task.status == TASK_STATUS_DONE:
        raise HTTPException(status_code=422, detail="Task is already completed")

    _validate_source_resolution(request.source_resolution, task)
    result = request.result.strip()
    source_updated = None

    old_status = task.status
    task.status = TASK_STATUS_DONE
    task.completed_at = datetime.utcnow()
    task.completion_result = result
    task.source_resolution = request.source_resolution

    if request.source_resolution == SOURCE_RESOLUTION_CLOSE_FAILURE:
        source_updated = _close_related_failure(db, task, request, current_user)

    create_audit_log(
        db,
        entity_type="task",
        entity_id=task.task_id,
        action="completed",
        field_name="status",
        old_value=old_status,
        new_value=TASK_STATUS_DONE,
        actor_user_id=current_user.user_id,
        actor=_actor_name(current_user),
        comment=request.comment,
        details={
            **_task_audit_details(task),
            "completion_result": task.completion_result,
            "source_resolution": task.source_resolution,
            "source_updated": source_updated,
        },
    )

    db.commit()
    db.refresh(task)
    return TaskCompleteResponse(
        task=TaskRead.model_validate(task),
        source_table=task.source_table,
        source_id=task.source_id,
        source_resolution=task.source_resolution or SOURCE_RESOLUTION_TASK_ONLY,
        source_updated=source_updated,
    )


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int,
    request: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(ROLE_OPERATOR)),
) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    changes: dict[str, tuple[Any, Any]] = {}
    _set_if_changed(task, "title", request.title.strip() if request.title is not None else None, changes)
    _set_if_changed(task, "description", _clean_optional(request.description), changes)
    if request.priority is not None:
        _validate_priority(request.priority)
        _set_if_changed(task, "priority", request.priority, changes)
    if request.status is not None:
        _validate_status(request.status)
        if request.status == TASK_STATUS_DONE and task.status != TASK_STATUS_DONE:
            raise HTTPException(
                status_code=422,
                detail="Use /api/tasks/{task_id}/complete to complete task with result",
            )
        _set_if_changed(task, "status", request.status, changes)
        if request.status != TASK_STATUS_DONE:
            _clear_task_completion(task, changes)
    if request.assigned_to is not None:
        assigned_user = _get_user_by_username_or_none(db, request.assigned_to)
        _set_if_changed(task, "assigned_user_id", assigned_user.user_id if assigned_user else None, changes)
        _set_if_changed(task, "assigned_to", _clean_optional(request.assigned_to), changes)
    if request.due_date is not None:
        _set_if_changed(task, "due_date", request.due_date, changes)

    if changes:
        create_audit_log(
            db,
            entity_type="task",
            entity_id=task.task_id,
            action="updated",
            actor_user_id=current_user.user_id,
            actor=_actor_name(current_user),
            comment=request.comment,
            details={
                "changes": {
                    field: {"old": old_value, "new": new_value}
                    for field, (old_value, new_value) in changes.items()
                },
                **_task_audit_details(task),
            },
        )
    db.commit()
    db.refresh(task)
    return task


def _get_ai_explanation_or_none(db: Session, ai_explanation_id: int | None) -> AiExplanation | None:
    if ai_explanation_id is None:
        return None
    ai_explanation = db.get(AiExplanation, ai_explanation_id)
    if ai_explanation is None:
        raise HTTPException(status_code=404, detail="AI explanation not found")
    return ai_explanation


def _validate_priority(priority: str) -> None:
    if priority not in TASK_PRIORITIES:
        raise HTTPException(status_code=422, detail=f"Unsupported task priority: {priority}")


def _validate_status(status: str) -> None:
    if status not in TASK_STATUSES:
        raise HTTPException(status_code=422, detail=f"Unsupported task status: {status}")


def _validate_source_resolution(source_resolution: str, task: Task) -> None:
    if source_resolution not in SOURCE_RESOLUTIONS:
        raise HTTPException(status_code=422, detail=f"Unsupported source resolution: {source_resolution}")
    if source_resolution == SOURCE_RESOLUTION_CLOSE_FAILURE and task.source_table != "failure_events":
        raise HTTPException(status_code=422, detail="close_failure is available only for failure task sources")


def _close_related_failure(
    db: Session,
    task: Task,
    request: TaskComplete,
    current_user: User,
) -> dict[str, Any]:
    failure = db.get(FailureEvent, task.source_id)
    if failure is None:
        raise HTTPException(status_code=404, detail="Related failure event not found")

    old_status = failure.status
    if failure.status != FAILURE_STATUS_CLOSED:
        try:
            update_failure_event_status(
                db,
                failure,
                status=FAILURE_STATUS_CLOSED,
                actor_user_id=current_user.user_id,
                actor=_actor_name(current_user),
                comment=request.comment or request.result,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "failure_id": failure.failure_id,
        "old_status": old_status,
        "new_status": FAILURE_STATUS_CLOSED,
        "failure_type": failure.failure_type,
        "severity": failure.severity,
    }


def _clear_task_completion(task: Task, changes: dict[str, tuple[Any, Any]]) -> None:
    if task.completed_at is not None:
        changes["completed_at"] = (task.completed_at, None)
        task.completed_at = None
    if task.completion_result is not None:
        changes["completion_result"] = (task.completion_result, None)
        task.completion_result = None
    if task.source_resolution is not None:
        changes["source_resolution"] = (task.source_resolution, None)
        task.source_resolution = None


def _set_if_changed(task: Task, field_name: str, value: Any, changes: dict[str, tuple[Any, Any]]) -> None:
    if value is None:
        return
    old_value = getattr(task, field_name)
    if old_value != value:
        setattr(task, field_name, value)
        changes[field_name] = (old_value, value)


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _get_user_by_username_or_none(db: Session, username: str | None) -> User | None:
    cleaned = _clean_optional(username)
    if cleaned is None:
        return None
    return db.scalar(select(User).where(User.username == cleaned))


def _actor_name(user: User) -> str:
    return user.full_name or user.username


def _task_audit_details(task: Task) -> dict[str, Any]:
    return {
        "source_table": task.source_table,
        "source_id": task.source_id,
        "ai_explanation_id": task.ai_explanation_id,
        "aircraft_id": task.aircraft_id,
        "aggregate_id": task.aggregate_id,
        "priority": task.priority,
        "status": task.status,
        "completion_result": task.completion_result,
        "source_resolution": task.source_resolution,
    }
