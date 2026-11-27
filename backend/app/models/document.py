"""ORM models for Load Documents (BOL, POD, Rate Con, Lumper) (Step 07)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin

DOCUMENT_TYPES = (
    "bol",
    "pod",
    "ratecon",
    "lumper_receipt",
    "scale_ticket",
    "fuel_receipt",
    "other",
)

DOCUMENT_STATUSES = (
    "pending_review",
    "confirmed",
    "rejected",
)


class Document(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """An immutable original freight document and its extracted review state."""

    __tablename__ = "load_document"
    __table_args__ = (
        CheckConstraint(
            f"document_type IN {DOCUMENT_TYPES}",
            name="ck_document_valid_type",
        ),
        CheckConstraint(
            f"status IN {DOCUMENT_STATUSES}",
            name="ck_document_valid_status",
        ),
        Index("ix_doc_org_load", "organization_id", "load_id"),
        Index("ix_doc_sha256", "organization_id", "sha256_hash"),
        Index("ix_doc_status", "organization_id", "status"),
    )

    load_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load.id", ondelete="CASCADE"),
        nullable=False,
    )
    driver_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("driver.id", ondelete="SET NULL"),
        nullable=True,
    )
    document_type: Mapped[str] = mapped_column(String(30), nullable=False)
    original_s3_key: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    status: Mapped[str] = mapped_column(
        String(30), default="pending_review", nullable=False
    )
    extracted_fields: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_account.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_via: Mapped[str] = mapped_column(
        String(30), default="telegram_bot", nullable=False
    )  # telegram_bot, dispatcher_upload
