"""ORM models for Carrier Compliance Vault & Expiry Monitoring (Step 08.4)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin

COMPLIANCE_DOC_CATEGORIES = (
    "authority_letter",
    "insurance_coi",
    "w9",
    "notice_of_assignment",
    "driver_cdl",
    "driver_med_card",
    "other",
)

COMPLIANCE_CONFIRM_STATUSES = (
    "unconfirmed",
    "confirmed",
    "rejected",
)

DRIVER_CREDENTIAL_CATEGORIES = ("driver_cdl", "driver_med_card")


class ComplianceDocument(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Versioned carrier (or optional sensitive driver) compliance document."""

    __tablename__ = "compliance_document"
    __table_args__ = (
        CheckConstraint(
            f"doc_category IN {COMPLIANCE_DOC_CATEGORIES}",
            name="ck_compliance_valid_category",
        ),
        CheckConstraint(
            f"confirmation_status IN {COMPLIANCE_CONFIRM_STATUSES}",
            name="ck_compliance_valid_confirm_status",
        ),
        Index("ix_compliance_org_carrier", "organization_id", "carrier_id"),
        Index("ix_compliance_org_expiry", "organization_id", "confirmed_expiry_date"),
    )

    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrier_client.id", ondelete="CASCADE"),
        nullable=False,
    )
    driver_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("driver.id", ondelete="SET NULL"),
        nullable=True,
    )
    doc_category: Mapped[str] = mapped_column(String(40), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_current_version: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    original_s3_key: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    # AI/OCR proposed metadata — NEVER authoritative until confirmed by a human
    proposed_expiry_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    proposed_policy_number: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # Authoritative human-confirmed metadata
    confirmed_expiry_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    confirmed_policy_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    confirmation_status: Mapped[str] = mapped_column(
        String(20), default="unconfirmed", server_default="unconfirmed", nullable=False
    )
    confirmed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_account.id", ondelete="SET NULL"),
        nullable=True,
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Privacy & retention metadata
    is_sensitive_driver_cred: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    privacy_notice: Mapped[str | None] = mapped_column(Text, nullable=True)
    retention_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    alerted_offsets: Mapped[list[int]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_account.id", ondelete="SET NULL"),
        nullable=True,
    )


class CompliancePolicySetting(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Per-tenant compliance monitoring offsets, retention, and optional driver cred toggle."""

    __tablename__ = "compliance_policy_setting"
    __table_args__ = (
        Index("uq_compliance_policy_org", "organization_id", unique=True),
    )

    alert_offsets_days: Mapped[list[int]] = mapped_column(
        JSONB, default=lambda: [30, 14, 7], server_default="[30, 14, 7]", nullable=False
    )
    retention_days: Mapped[int] = mapped_column(Integer, default=2555, nullable=False)  # ~7 years
    enable_driver_credentials: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    fmcsa_recheck_interval_hours: Mapped[int] = mapped_column(
        Integer, default=24, server_default="24", nullable=False
    )
    last_fmcsa_recheck_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at_policy: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
