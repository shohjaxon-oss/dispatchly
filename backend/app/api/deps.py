"""FastAPI dependency — authenticated current user from JWT."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from app.core.security import decode_token
from app.schemas.errors import ForbiddenError, UnauthorizedError

_bearer = HTTPBearer(auto_error=False)


class CurrentUser:
    """Decoded JWT claims for the current request."""

    def __init__(
        self,
        user_id: uuid.UUID,
        org_id: uuid.UUID,
        email: str,
        role: str,
        mfa_level: int,
    ) -> None:
        self.user_id = user_id
        self.org_id = org_id
        self.email = email
        self.role = role
        self.mfa_level = mfa_level


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> CurrentUser:
    if credentials is None:
        raise UnauthorizedError("Missing Authorization header")
    try:
        payload = decode_token(credentials.credentials)
    except JWTError as exc:
        raise UnauthorizedError(f"Invalid or expired token: {exc}") from exc

    if payload.get("type") != "access":
        raise UnauthorizedError("Token is not an access token")

    try:
        user = CurrentUser(
            user_id=uuid.UUID(payload["sub"]),
            org_id=uuid.UUID(payload["org"]),
            email=payload.get("email", ""),
            role=payload.get("role", "dispatcher"),
            mfa_level=payload.get("mfa", 0),
        )
    except (KeyError, ValueError) as exc:
        raise UnauthorizedError(f"Malformed token claims: {exc}") from exc

    return user


def require_role(*roles: str) -> Callable[..., Any]:
    """Dependency factory — raises 403 if user role is not in allowed set."""

    async def check(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if user.role not in roles:
            raise ForbiddenError(
                f"Role '{user.role}' is not allowed. Required: {list(roles)}"
            )
        return user

    return check


def require_mfa(level: int = 1) -> Callable[..., Any]:
    """Dependency factory — raises 403 if MFA assurance level is insufficient."""

    async def check(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if user.mfa_level < level:
            raise ForbiddenError(
                "MFA verification required for this operation",
                required_mfa_level=level,
                current_mfa_level=user.mfa_level,
            )
        return user

    return check
