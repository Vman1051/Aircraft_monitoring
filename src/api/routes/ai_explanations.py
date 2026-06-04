from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import AiExplanation


router = APIRouter()


class AiExplanationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ai_explanation_id: int
    source_table: str
    source_id: int
    alert_type: str | None
    severity: str | None
    aircraft_id: int | None
    aggregate_id: int | None
    question: str | None
    prompt: str
    answer: str
    model_name: str | None
    created_by_user_id: int | None
    created_by: str | None
    created_at: datetime


@router.get("", response_model=list[AiExplanationRead])
def list_ai_explanations(
    source_table: str | None = None,
    source_id: int | None = None,
    aircraft_id: int | None = None,
    aggregate_id: int | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[AiExplanation]:
    query = (
        select(AiExplanation)
        .order_by(AiExplanation.created_at.desc(), AiExplanation.ai_explanation_id.desc())
        .offset(skip)
        .limit(limit)
    )

    if source_table:
        query = query.where(AiExplanation.source_table == source_table)
    if source_id is not None:
        query = query.where(AiExplanation.source_id == source_id)
    if aircraft_id is not None:
        query = query.where(AiExplanation.aircraft_id == aircraft_id)
    if aggregate_id is not None:
        query = query.where(AiExplanation.aggregate_id == aggregate_id)

    return list(db.scalars(query))


@router.get("/{ai_explanation_id}", response_model=AiExplanationRead)
def get_ai_explanation(ai_explanation_id: int, db: Session = Depends(get_db)) -> AiExplanation:
    ai_explanation = db.get(AiExplanation, ai_explanation_id)
    if ai_explanation is None:
        raise HTTPException(status_code=404, detail="AI explanation not found")
    return ai_explanation
