"""Notification Center ORM models — Notifications, Delivery Logs, and Preferences."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class Notification(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """A generated notification targeting a user within a tenant."""

    __tablename__ = "notification"
    __table_args__ = (
        Index("ix_notification_recipient_read", "recipient_user_id", "is_read", "created_at"),
        Index("ix_notification_org_dedupe", "organization_id", "dedupe_key"),
    )

    recipient_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)  # info, warning, critical, error
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    # Safe sanitized metadata
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        nullable=False,
        default=dict,
    )

    dedupe_key: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    channels: Mapped[list[str]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        nullable=False,
        default=list,
    )

    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class NotificationDeliveryLog(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Delivery log for a notification across target channels."""

    __tablename__ = "notification_delivery_log"
    __table_args__ = (
        Index("ix_delivery_log_notif", "notification_id", "channel"),
        Index("ix_delivery_log_org_status", "organization_id", "status"),
    )

    notification_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("notification.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    channel: Mapped[str] = mapped_column(String(32), nullable=False)  # in_app, email, telegram
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="queued",
    )  # queued, sent, failed, suppressed_quiet_hours, suppressed_digest, suppressed_preference, suppressed_rate_cap
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class NotificationPreference(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Per-user notification delivery and schedule preferences."""

    __tablename__ = "notification_preference"
    __table_args__ = (
        Index("ix_notif_pref_user_org", "user_id", "organization_id", unique=True),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )
    quiet_hours_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quiet_hours_start: Mapped[str] = mapped_column(String(5), default="22:00", nullable=False)
    quiet_hours_end: Mapped[str] = mapped_column(String(5), default="07:00", nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)

    digest_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # {event_type: {"in_app": True, "email": False, "telegram": True}}
    channel_preferences: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        nullable=False,
        default=dict,
    )
    snoozed_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
