"""ORM models for Extraction Pipeline — ExtractionRecord and DraftReview."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, Uuid

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin


class ExtractionRecord(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Structured extraction result tied to an inbound message or raw text intake."""

    __tablename__ = "extraction_record"

    message_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("message.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    load_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("load.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Raw intake text
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Classification: load_offer, rate_confirmation, load_tender, check_call_request, payment_notice, other
    message_type: Mapped[str] = mapped_column(String(32), default="load_offer", nullable=False, index=True)

    # Structured fields adhering to docs/schema/extraction.v1.json
    extracted_data: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        default=dict,
        nullable=False,
    )

    # Field-level calibrated confidence scores: { "overall": 0.95, "origin": 0.98, ... }
    confidence_scores: Mapped[dict[str, float]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        default=dict,
        nullable=False,
    )

    # Grounded evidence spans: [ { "field": "rate", "char_start": 42, "char_end": 47, "text_snippet": "$2450" } ]
    evidence_spans: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        default=list,
        nullable=False,
    )

    # Lifecycle: "pending", "extracted", "needs_review", "approved", "rejected"
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Human-in-the-loop audit
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_account.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Outbound draft replies with verified load fact numbers
    draft_data: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        nullable=True,
    )
    draft_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    draft_approved_key: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Relationships
    message = relationship("Message", foreign_keys=[message_id], backref="extractions")
