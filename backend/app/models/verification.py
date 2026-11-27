"""ORM models for Broker Verification and Fraud Signals (Step 06)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, Uuid

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin


class BrokerVerification(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Immutable audit snapshot of an official FMCSA broker verification check."""

    __tablename__ = "broker_verification"

    broker_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("broker.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Lifecycle: "verified", "not_found", "unknown", "error", "stale"
    status: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False, index=True)

    # Official registry attributes
    legal_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dba_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mc_number: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    dot_number: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)

    # Authority & Bond
    authority_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN", nullable=False)
    operating_type: Mapped[str] = mapped_column(String(32), default="UNKNOWN", nullable=False)
    bond_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN", nullable=False)
    bond_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    bond_underwriter: Mapped[str | None] = mapped_column(String(255), nullable=True)
    safety_rating: Mapped[str] = mapped_column(String(32), default="UNKNOWN", nullable=False)

    # Provenance tracking
    source: Mapped[str] = mapped_column(String(128), nullable=False)  # fmcsa_qcmobile, fmcsa_li, manual_override
    endpoint: Mapped[str] = mapped_column(String(500), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        default=dict,
        nullable=False,
    )
    ttl_seconds: Mapped[int] = mapped_column(Integer, default=86400, nullable=False)  # 24 hours

    # Supervisor Manual Override
    is_manual_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    overridden_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_account.id", ondelete="SET NULL"),
        nullable=True,
    )
    overridden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    signals: Mapped[list[VerificationSignal]] = relationship(
        "VerificationSignal",
        back_populates="verification",
        cascade="all, delete-orphan",
    )


class VerificationSignal(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Factual, evidence-grounded fraud or compliance signal emitted by the signals engine."""

    __tablename__ = "verification_signal"

    verification_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("broker_verification.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    rule_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(16), default="info", nullable=False)  # info, warning, critical
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_data: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        default=dict,
        nullable=False,
    )

    verification: Mapped[BrokerVerification] = relationship("BrokerVerification", back_populates="signals")
