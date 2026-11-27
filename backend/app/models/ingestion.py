"""ORM models for Ingestion Pipeline — Inbound Addresses, Messages, Attachments, and Ingestion Jobs."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, Uuid

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin


class InboundAddress(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Unguessable forwarding email address dedicated to a tenant carrier."""

    __tablename__ = "inbound_address"

    carrier_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("carrier_client.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    local_part: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Optional sender domain allowlist (e.g. ["chrobinson.com", "tql.com"])
    allowed_domains: Mapped[list[str] | None] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        nullable=True,
    )

    # Usage stats
    daily_quota: Mapped[int] = mapped_column(Integer, default=500, nullable=False)
    messages_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    messages: Mapped[list[Message]] = relationship("Message", back_populates="inbound_address")


class Message(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Unified inbound message (Email, Paste, API Upload)."""

    __tablename__ = "message"

    inbound_address_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("inbound_address.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    carrier_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("carrier_client.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    load_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("load.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Channel: "email", "paste", "upload"
    channel: Mapped[str] = mapped_column(String(32), default="email", nullable=False, index=True)

    # Status: "new", "processing", "needs_review", "linked", "ignored", "failed"
    status: Mapped[str] = mapped_column(String(32), default="new", nullable=False, index=True)

    # Pipeline stage: "received", "stored", "parsed", "text_extracted", "ready_for_extraction", "failed"
    stage: Mapped[str] = mapped_column(String(32), default="received", nullable=False, index=True)

    # Email header identifiers
    message_id_header: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    in_reply_to: Mapped[str | None] = mapped_column(String(255), nullable=True)
    references_header: Mapped[str | None] = mapped_column(Text, nullable=True)
    thread_key: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)

    sender: Mapped[str] = mapped_column(String(255), nullable=False)
    recipient: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), default="", nullable=False)

    # Content
    raw_storage_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    clean_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    snippet: Mapped[str] = mapped_column(String(255), default="", nullable=False)

    # Security & Verification
    spf_result: Mapped[str | None] = mapped_column(String(32), nullable=True)
    dkim_result: Mapped[str | None] = mapped_column(String(32), nullable=True)
    dmarc_result: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_quarantined: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quarantine_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Metadata & Extracted Payload
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(SQLiteJSON(), "sqlite"),
        default=dict,
        nullable=False,
    )

    inbound_address: Mapped[InboundAddress | None] = relationship("InboundAddress", back_populates="messages")
    attachments: Mapped[list[Attachment]] = relationship("Attachment", back_populates="message", cascade="all, delete-orphan")
    jobs: Mapped[list[IngestionJob]] = relationship("IngestionJob", back_populates="message", cascade="all, delete-orphan")


class Attachment(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """File attachment linked to an inbound message."""

    __tablename__ = "attachment"

    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("message.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    # Extraction status: "pending", "extracted", "ocr_processed", "failed"
    extraction_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    ocr_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Security
    virus_scan_passed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_quarantined: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    message: Mapped[Message] = relationship("Message", back_populates="attachments")


class IngestionJob(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Stateful worker processing tracking for each message/attachment stage."""

    __tablename__ = "ingestion_job"

    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("message.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attachment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("attachment.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    stage: Mapped[str] = mapped_column(String(64), nullable=False)  # store, parse, text_extract, ocr
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)  # pending, running, completed, failed, dead_letter
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    message: Mapped[Message] = relationship("Message", back_populates="jobs")
