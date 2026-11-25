"""ORM models — Organization, UserAccount, Membership."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class Organization(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """A tenant organisation (dispatch company)."""

    __tablename__ = "organization"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    plan: Mapped[str] = mapped_column(String(50), default="free", nullable=False)
    mc_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    dot_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    members: Mapped[list[Membership]] = relationship("Membership", back_populates="organization")


class UserAccount(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """A YOLBARS user (email + bcrypt password, may belong to many orgs)."""

    __tablename__ = "user_account"

    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_secret: Mapped[str | None] = mapped_column(String(64), nullable=True)  # TOTP secret

    memberships: Mapped[list[Membership]] = relationship("Membership", back_populates="user")


class Membership(Base, UUIDMixin, TimestampMixin):
    """Junction: user ↔ organisation with a role."""

    __tablename__ = "membership"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_account.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organization.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(50), default="dispatcher", nullable=False)
    is_owner: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    invitation_token: Mapped[str | None] = mapped_column(String(128), nullable=True)
    invitation_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped[UserAccount] = relationship("UserAccount", back_populates="memberships")
    organization: Mapped[Organization] = relationship("Organization", back_populates="members")
