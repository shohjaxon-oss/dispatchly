"""ORM models for Telegram Driver Bot Infrastructure & Channels (Step 07)."""

from __future__ import annotations

import datetime
import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin


class TelegramUpdateLog(Base, UUIDMixin, TimestampMixin):
    """Immutable log of processed Telegram update IDs for strict deduplication."""

    __tablename__ = "telegram_update_log"
    __table_args__ = (
        Index("uq_telegram_update_id", "update_id", unique=True),
    )

    update_id: Mapped[int] = mapped_column(BigInteger, nullable=False, unique=True)
    update_type: Mapped[str] = mapped_column(String(50), nullable=False)
    telegram_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    chat_id_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class DriverChannel(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Binds a verified driver to their authenticated Telegram user and chat."""

    __tablename__ = "driver_channel"
    __table_args__ = (
        Index("uq_driver_channel_org_driver", "organization_id", "driver_id", unique=True),
        Index("uq_driver_channel_telegram_user", "telegram_user_id", unique=True),
        Index("ix_driver_channel_status", "organization_id", "status"),
    )

    driver_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("driver.id", ondelete="CASCADE"),
        nullable=False,
    )
    telegram_user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    telegram_chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    telegram_username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="uz", nullable=False)  # uz, ru, en
    consent_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    consented_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(30), default="pending_consent", nullable=False
    )  # pending_consent, active, blocked, unlinked

    last_location_lat: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    last_location_lon: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    last_location_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_active_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DriverLinkToken(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Expiring, single-use, hashed-at-rest token for driver deep-link onboarding."""

    __tablename__ = "driver_link_token"
    __table_args__ = (
        Index("uq_driver_link_token_hash", "token_hash", unique=True),
        Index("ix_driver_link_org_driver", "organization_id", "driver_id"),
    )

    driver_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("driver.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    @property
    def is_expired(self) -> bool:
        return datetime.datetime.now(datetime.timezone.utc) >= self.expires_at

    @property
    def is_used(self) -> bool:
        return self.used_at is not None


class DriverLocationPing(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Time-series location ping recorded only while an active load is in transit."""

    __tablename__ = "driver_location_ping"
    __table_args__ = (
        Index("ix_location_ping_org_driver_time", "organization_id", "driver_id", "recorded_at"),
        Index("ix_location_ping_load", "organization_id", "load_id"),
    )

    driver_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("driver.id", ondelete="CASCADE"),
        nullable=False,
    )
    load_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load.id", ondelete="SET NULL"),
        nullable=True,
    )
    latitude: Mapped[float] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[float] = mapped_column(Numeric(9, 6), nullable=False)
    accuracy_m: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    is_live: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recorded_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
