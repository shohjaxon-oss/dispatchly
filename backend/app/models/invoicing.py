"""ORM models for Invoicing, Factoring Packets, and Payment Tracking (Step 08.3)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin, VersionMixin

INVOICE_STATUSES = (
    "draft",
    "sent",
    "partially_paid",
    "paid",
    "void",
)

INVOICE_LINE_TYPES = (
    "linehaul",
    "fuel_surcharge",
    "detention",
    "lumper",
    "tonu",
    "layover",
    "other",
)


class InvoiceSequence(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Per-tenant / per-carrier gap-free, race-safe invoice number sequence."""

    __tablename__ = "invoice_sequence"
    __table_args__ = (
        Index(
            "uq_invoice_seq_org_carrier",
            "organization_id",
            "carrier_id",
            unique=True,
        ),
    )

    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrier_client.id", ondelete="CASCADE"),
        nullable=False,
    )
    prefix: Mapped[str] = mapped_column(
        String(20), default="INV", server_default="INV", nullable=False
    )
    last_number: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )


class Invoice(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin, VersionMixin):
    """A carrier freight invoice tied to a load and optional broker/factor."""

    __tablename__ = "invoice"
    __table_args__ = (
        CheckConstraint(
            f"status IN {INVOICE_STATUSES}",
            name="ck_invoice_valid_status",
        ),
        CheckConstraint("subtotal_usd >= 0", name="ck_invoice_subtotal_non_negative"),
        CheckConstraint("total_usd >= 0", name="ck_invoice_total_non_negative"),
        CheckConstraint("amount_paid_usd >= 0", name="ck_invoice_paid_non_negative"),
        Index(
            "uq_invoice_org_carrier_number",
            "organization_id",
            "carrier_id",
            "invoice_number",
            unique=True,
        ),
        Index("ix_invoice_org_status", "organization_id", "status"),
        Index("ix_invoice_org_broker", "organization_id", "broker_id"),
        Index("ix_invoice_org_load", "organization_id", "load_id"),
    )

    load_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load.id", ondelete="RESTRICT"),
        nullable=False,
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrier_client.id", ondelete="RESTRICT"),
        nullable=False,
    )
    broker_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("broker.id", ondelete="SET NULL"),
        nullable=True,
    )

    invoice_number: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="draft", server_default="draft", nullable=False
    )
    currency: Mapped[str] = mapped_column(
        String(3), default="USD", server_default="USD", nullable=False
    )
    payment_terms: Mapped[str] = mapped_column(
        String(60), default="Net 30", server_default="Net 30", nullable=False
    )
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    subtotal_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    total_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    amount_paid_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )

    # Immutable snapshot stored once sent
    immutable_pdf_s3_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    immutable_pdf_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    recipient_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    submission_channel: Mapped[str | None] = mapped_column(String(30), nullable=True)

    tax_note: Mapped[str] = mapped_column(
        String(255),
        default="Tax handling is out of scope and remains per-tenant responsibility.",
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_account.id", ondelete="SET NULL"),
        nullable=True,
    )

    lines: Mapped[list[InvoiceLineItem]] = relationship(
        "InvoiceLineItem",
        back_populates="invoice",
        cascade="all, delete-orphan",
    )
    payments: Mapped[list[InvoicePayment]] = relationship(
        "InvoicePayment",
        back_populates="invoice",
        cascade="all, delete-orphan",
    )


class InvoiceLineItem(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Line item belonging to an invoice (rate item or accessorial with optional evidence)."""

    __tablename__ = "invoice_line_item"
    __table_args__ = (
        CheckConstraint(
            f"item_type IN {INVOICE_LINE_TYPES}",
            name="ck_invoice_line_valid_type",
        ),
        CheckConstraint("quantity > 0", name="ck_invoice_line_positive_qty"),
        CheckConstraint("amount_usd >= 0", name="ck_invoice_line_non_negative"),
        Index("ix_invoice_line_org_invoice", "organization_id", "invoice_id"),
    )

    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("invoice.id", ondelete="CASCADE"),
        nullable=False,
    )
    rate_item_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load_rate_item.id", ondelete="SET NULL"),
        nullable=True,
    )
    evidence_document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load_document.id", ondelete="SET NULL"),
        nullable=True,
    )
    item_type: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("1.00"), nullable=False
    )
    unit_rate_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    invoice: Mapped[Invoice] = relationship("Invoice", back_populates="lines")


class InvoicePayment(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Manual payment record against an invoice (no automated money movement)."""

    __tablename__ = "invoice_payment"
    __table_args__ = (
        CheckConstraint("amount_usd > 0", name="ck_invoice_payment_positive"),
        Index("ix_invoice_payment_org_invoice", "organization_id", "invoice_id"),
    )

    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("invoice.id", ondelete="CASCADE"),
        nullable=False,
    )
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payment_method: Mapped[str] = mapped_column(
        String(40), default="ach_manual", nullable=False
    )
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_account.id", ondelete="SET NULL"),
        nullable=True,
    )

    invoice: Mapped[Invoice] = relationship("Invoice", back_populates="payments")
