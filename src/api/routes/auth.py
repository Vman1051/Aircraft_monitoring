from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth_dependencies import (
    ROLE_ADMIN,
    ROLE_LABELS,
    ROLE_OPERATOR,
    ROLE_VIEWER,
    get_current_user,
    require_role,
)
from src.core.config import settings
from src.core.security import create_access_token, hash_password, verify_password
from src.database.connection import get_db
from src.database.models import User


router = APIRouter()

USER_ROLES = (ROLE_VIEWER, ROLE_OPERATOR, ROLE_ADMIN)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    username: str
    full_name: str | None
    role: str
    is_active: bool
    created_at: datetime


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=1, max_length=200)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserRead


class UserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6, max_length=200)
    full_name: str | None = Field(default=None, max_length=100)
    role: str = Field(default=ROLE_VIEWER, max_length=30)
    is_active: bool = True


class UserUpdate(BaseModel):
    password: str | None = Field(default=None, min_length=6, max_length=200)
    full_name: str | None = Field(default=None, max_length=100)
    role: str | None = Field(default=None, max_length=30)
    is_active: bool | None = None


class RoleRead(BaseModel):
    role: str
    label: str


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user = db.scalar(select(User).where(User.username == request.username.strip()))
    if user is None or not user.is_active or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    token = create_access_token(
        user_id=user.user_id,
        username=user.username,
        role=user.role,
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )
    return LoginResponse(
        access_token=token,
        expires_at=expires_at,
        user=UserRead.model_validate(user),
    )


@router.get("/me", response_model=UserRead)
def get_me(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/roles", response_model=list[RoleRead])
def list_roles() -> list[RoleRead]:
    return [RoleRead(role=role, label=ROLE_LABELS[role]) for role in USER_ROLES]


@router.get("/users", response_model=list[UserRead])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(ROLE_ADMIN)),
) -> list[User]:
    return list(db.scalars(select(User).order_by(User.user_id)))


@router.post("/users", response_model=UserRead, status_code=201)
def create_user(
    request: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(ROLE_ADMIN)),
) -> User:
    role = _validate_role(request.role)
    username = request.username.strip()
    if db.scalar(select(User).where(User.username == username)) is not None:
        raise HTTPException(status_code=409, detail="Username already exists")

    user = User(
        username=username,
        full_name=_clean_optional(request.full_name),
        password_hash=hash_password(request.password),
        role=role,
        is_active=request.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    request: UserUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(ROLE_ADMIN)),
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if request.full_name is not None:
        user.full_name = _clean_optional(request.full_name)
    if request.password is not None:
        user.password_hash = hash_password(request.password)
    if request.role is not None:
        user.role = _validate_role(request.role)
    if request.is_active is not None:
        user.is_active = request.is_active

    db.commit()
    db.refresh(user)
    return user


def _validate_role(role: str) -> str:
    if role not in USER_ROLES:
        raise HTTPException(status_code=422, detail=f"Unsupported role: {role}")
    return role


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None
