"""Auth API router — register, login, refresh, invite."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.auth import (
    InviteRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def _svc(db: Annotated[AsyncSession, Depends(get_session)]) -> AuthService:
    return AuthService(db)


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    body: RegisterRequest,
    svc: Annotated[AuthService, Depends(_svc)],
) -> TokenResponse:
    """Create a new user + organisation and return tokens."""
    return await svc.register(body)


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    svc: Annotated[AuthService, Depends(_svc)],
) -> TokenResponse:
    """Authenticate and return JWT access + refresh tokens."""
    return await svc.login(body)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    body: RefreshRequest,
    svc: Annotated[AuthService, Depends(_svc)],
) -> TokenResponse:
    """Exchange a refresh token for a new access token."""
    return await svc.refresh(body.refresh_token)


@router.get("/me", response_model=UserOut)
async def me(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> UserOut:
    """Return the current user's profile."""
    from app.models.auth import UserAccount
    db_user = await db.get(UserAccount, user.user_id)
    if not db_user:
        from app.schemas.errors import NotFoundError
        raise NotFoundError("User not found")
    return UserOut.model_validate(db_user)


@router.post("/invite", status_code=201)
async def invite_member(
    body: InviteRequest,
    user: Annotated[CurrentUser, Depends(require_role("owner", "admin"))],
    svc: Annotated[AuthService, Depends(_svc)],
) -> dict[str, str]:
    """Invite a user to the current organisation."""
    return await svc.invite_member(body, user.org_id, user.role)
