"""Auth service — register, login, refresh, invite."""

from __future__ import annotations

import secrets
import uuid

from slugify import slugify
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.auth import Membership, Organization, UserAccount
from app.schemas.auth import (
    InviteRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ── Register ──────────────────────────────────────────────────────────────

    async def register(self, req: RegisterRequest) -> TokenResponse:
        # Check duplicate email
        existing = await self.db.scalar(
            select(UserAccount).where(UserAccount.email == req.email)
        )
        if existing:
            raise ConflictError(f"Email '{req.email}' is already registered")

        # Create org
        slug_base = slugify(req.org_name)
        slug = await self._unique_slug(slug_base)
        org = Organization(name=req.org_name, slug=slug)
        self.db.add(org)
        await self.db.flush()  # get org.id

        # Create user
        user = UserAccount(
            email=req.email,
            hashed_password=hash_password(req.password),
            full_name=req.full_name,
        )
        self.db.add(user)
        await self.db.flush()

        # Create owner membership
        membership = Membership(
            user_id=user.id,
            organization_id=org.id,
            role="owner",
            is_owner=True,
            invitation_accepted=True,
        )
        self.db.add(membership)
        await self.db.commit()

        return self._issue_tokens(user, org)

    # ── Login ─────────────────────────────────────────────────────────────────

    async def login(self, req: LoginRequest) -> TokenResponse:
        user = await self.db.scalar(
            select(UserAccount).where(UserAccount.email == req.email)
        )
        if not user or not user.hashed_password:
            raise UnauthorizedError("Invalid email or password")
        if not verify_password(req.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise ForbiddenError("Account is deactivated")

        # MFA check
        if user.mfa_enabled:
            if not req.totp_code:
                raise ForbiddenError("TOTP code required", mfa_required=True)
            # TODO: verify TOTP via pyotp in 02.3

        # Get primary membership
        membership = await self.db.scalar(
            select(Membership).where(
                Membership.user_id == user.id,
                Membership.invitation_accepted.is_(True),
            )
        )
        if not membership:
            raise ForbiddenError("No active organisation membership found")

        org = await self.db.get(Organization, membership.organization_id)
        if not org:
            raise NotFoundError("Organisation not found")

        return self._issue_tokens(user, org, role=membership.role)

    # ── Refresh ───────────────────────────────────────────────────────────────

    async def refresh(self, refresh_token: str) -> TokenResponse:
        from jose import JWTError

        try:
            payload = decode_token(refresh_token)
        except JWTError as exc:
            raise UnauthorizedError(f"Invalid refresh token: {exc}") from exc

        if payload.get("type") != "refresh":
            raise UnauthorizedError("Token is not a refresh token")

        user = await self.db.get(UserAccount, uuid.UUID(payload["sub"]))
        if not user or not user.is_active:
            raise UnauthorizedError("User not found or inactive")

        org = await self.db.get(Organization, uuid.UUID(payload["org"]))
        if not org:
            raise UnauthorizedError("Organisation not found")

        return self._issue_tokens(user, org)

    # ── Invite ────────────────────────────────────────────────────────────────

    async def invite_member(
        self,
        req: InviteRequest,
        org_id: uuid.UUID,
        inviter_role: str,
    ) -> dict[str, str]:
        if inviter_role not in ("owner", "admin"):
            raise ForbiddenError("Only owners and admins can invite members")

        # Upsert user account (may not have password yet)
        user = await self.db.scalar(
            select(UserAccount).where(UserAccount.email == req.email)
        )
        if not user:
            user = UserAccount(email=req.email, hashed_password=None)
            self.db.add(user)
            await self.db.flush()

        # Check no existing accepted membership
        existing = await self.db.scalar(
            select(Membership).where(
                Membership.user_id == user.id,
                Membership.organization_id == org_id,
                Membership.invitation_accepted.is_(True),
            )
        )
        if existing:
            raise ConflictError(f"User '{req.email}' is already a member")

        token = secrets.token_urlsafe(32)
        membership = Membership(
            user_id=user.id,
            organization_id=org_id,
            role=req.role,
            invitation_token=token,
            invitation_accepted=False,
        )
        self.db.add(membership)
        await self.db.commit()

        # TODO: send invitation email via outbox in 02.4
        return {"invitation_token": token, "email": req.email}

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _issue_tokens(
        self,
        user: UserAccount,
        org: Organization,
        *,
        role: str = "dispatcher",
    ) -> TokenResponse:
        from app.core.config import get_settings

        settings = get_settings()
        access = create_access_token(
            str(user.id),
            org_id=str(org.id),
            role=role,
            extra={"email": user.email},
        )
        refresh = create_refresh_token(str(user.id), org_id=str(org.id))
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )

    async def _unique_slug(self, base: str) -> str:
        slug = base
        counter = 1
        while True:
            exists = await self.db.scalar(
                select(Organization).where(Organization.slug == slug)
            )
            if not exists:
                return slug
            slug = f"{base}-{counter}"
            counter += 1
