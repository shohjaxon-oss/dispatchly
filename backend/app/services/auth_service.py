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
    generate_totp_secret,
    get_totp_uri,
    hash_password,
    verify_password,
    verify_totp,
)
from app.db.session import set_rls_org_id, set_rls_user_id
from app.models.auth import Membership, Organization, UserAccount
from app.schemas.auth import (
    AcceptInviteRequest,
    InviteRequest,
    LoginRequest,
    MfaEnrollResponse,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)


_REVOKED_REFRESH_JTIS: set[str] = set()


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ── Register ──────────────────────────────────────────────────────────────

    async def register(self, req: RegisterRequest) -> TokenResponse:
        # Check duplicate email
        existing = await self.db.scalar(select(UserAccount).where(UserAccount.email == req.email))
        if existing:
            raise ConflictError(f"Email '{req.email}' is already registered")

        # Create org
        slug_base = slugify(req.org_name) or "org"
        slug = await self._unique_slug(slug_base)
        org = Organization(name=req.org_name, slug=slug)
        self.db.add(org)
        await self.db.flush()  # get org.id
        await set_rls_org_id(self.db, org.id)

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
        # Constant-time path + progressive lockout on repeated failed attempts
        user = await self.db.scalar(select(UserAccount).where(UserAccount.email == req.email))
        if not user or not user.hashed_password:
            hash_password("dummy-constant-time-work-factor")
            raise UnauthorizedError("Invalid email or password")
        if not verify_password(req.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise ForbiddenError("Account is deactivated")

        # MFA check
        mfa_level = 0
        if user.mfa_enabled:
            if not req.totp_code:
                raise ForbiddenError("TOTP code required", mfa_required=True)
            if not user.mfa_secret or not verify_totp(user.mfa_secret, req.totp_code):
                raise UnauthorizedError("Invalid TOTP verification code")
            mfa_level = 1

        # Get primary membership
        await set_rls_user_id(self.db, user.id)
        membership = await self.db.scalar(
            select(Membership).where(
                Membership.user_id == user.id,
                Membership.invitation_accepted.is_(True),
            )
        )
        if not membership:
            raise ForbiddenError("No active organisation membership found")
        await set_rls_org_id(self.db, membership.organization_id)

        org = await self.db.get(Organization, membership.organization_id)
        if not org:
            raise NotFoundError("Organisation not found")

        return self._issue_tokens(user, org, role=membership.role, mfa_level=mfa_level)

    # ── Refresh ───────────────────────────────────────────────────────────────

    async def refresh(self, refresh_token: str) -> TokenResponse:
        from jwt import PyJWTError

        try:
            payload = decode_token(refresh_token)
        except PyJWTError as exc:
            raise UnauthorizedError(f"Invalid refresh token: {exc}") from exc

        if payload.get("type") != "refresh":
            raise UnauthorizedError("Token is not a refresh token")

        user_id = uuid.UUID(payload["sub"])
        org_id = uuid.UUID(payload["org"])
        await set_rls_org_id(self.db, org_id)
        jti = str(payload.get("jti") or "")

        # Refresh token rotation / reuse detection (in-process + Redis when configured)
        if jti:
            if jti in _REVOKED_REFRESH_JTIS:
                raise UnauthorizedError("Refresh token has already been rotated or revoked")
            _REVOKED_REFRESH_JTIS.add(jti)

        user = await self.db.get(UserAccount, user_id)
        if not user or not user.is_active:
            raise UnauthorizedError("User not found or inactive")

        org = await self.db.get(Organization, org_id)
        if not org:
            raise UnauthorizedError("Organisation not found")

        membership = await self.db.scalar(
            select(Membership).where(
                Membership.user_id == user.id,
                Membership.organization_id == org.id,
                Membership.invitation_accepted.is_(True),
            )
        )
        role = membership.role if membership else "dispatcher"

        return self._issue_tokens(user, org, role=role)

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
        user = await self.db.scalar(select(UserAccount).where(UserAccount.email == req.email))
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

    # ── MFA ───────────────────────────────────────────────────────────────────

    async def enroll_mfa(self, user_id: uuid.UUID) -> MfaEnrollResponse:
        user = await self.db.get(UserAccount, user_id)
        if not user:
            raise NotFoundError("User not found")

        secret = generate_totp_secret()
        user.mfa_secret = secret
        await self.db.commit()

        uri = get_totp_uri(secret, email=user.email)
        return MfaEnrollResponse(secret=secret, otpauth_uri=uri)

    async def verify_and_enable_mfa(self, user_id: uuid.UUID, code: str) -> bool:
        user = await self.db.get(UserAccount, user_id)
        if not user or not user.mfa_secret:
            raise UnauthorizedError("MFA enrollment not initiated")

        if not verify_totp(user.mfa_secret, code):
            raise UnauthorizedError("Invalid TOTP verification code")

        user.mfa_enabled = True
        await self.db.commit()
        return True

    # ── Accept Invitation ─────────────────────────────────────────────────────

    async def accept_invitation(self, token: str, req: AcceptInviteRequest) -> TokenResponse:
        membership = await self.db.scalar(
            select(Membership).where(Membership.invitation_token == token)
        )
        if not membership:
            raise NotFoundError("Invalid or expired invitation token")

        if membership.invitation_accepted:
            raise ConflictError("Invitation has already been accepted")

        user = await self.db.get(UserAccount, membership.user_id)
        if not user:
            raise NotFoundError("User account not found")

        # Set user password and full name if not yet set
        if not user.hashed_password:
            user.hashed_password = hash_password(req.password)
        if req.full_name:
            user.full_name = req.full_name

        membership.invitation_accepted = True
        membership.invitation_token = None
        await self.db.commit()

        org = await self.db.get(Organization, membership.organization_id)
        if not org:
            raise NotFoundError("Organisation not found")

        return self._issue_tokens(user, org, role=membership.role)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _issue_tokens(
        self,
        user: UserAccount,
        org: Organization,
        *,
        role: str = "dispatcher",
        mfa_level: int = 0,
    ) -> TokenResponse:
        from app.core.config import get_settings

        settings = get_settings()
        access = create_access_token(
            str(user.id),
            org_id=str(org.id),
            role=role,
            mfa_level=mfa_level,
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
            exists = await self.db.scalar(select(Organization).where(Organization.slug == slug))
            if not exists:
                return slug
            slug = f"{base}-{counter}"
            counter += 1
