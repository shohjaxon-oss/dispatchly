"""Pydantic schemas for Invoicing, Factoring Packets, Accessorials, and Aging (Step 08.3)."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InvoiceLineCreate(BaseModel):
    item_type: Literal[
        "linehaul",
        "fuel_surcharge",
        "detention",
        "lumper",
        "tonu",
        "layover",
        "other",
    ]
    description: str = Field(..., min_length=1, max_length=255)
    quantity: Decimal = Field(default=Decimal("1.00"), gt=Decimal("0"))
    unit_rate_usd: Decimal = Field(..., ge=Decimal("0"))
    rate_item_id: uuid.UUID | None = None
    evidence_document_id: uuid.UUID | None = None


class InvoiceLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    item_type: str
    description: str
    quantity: Decimal
    unit_rate_usd: Decimal
    amount_usd: Decimal
    rate_item_id: uuid.UUID | None
    evidence_document_id: uuid.UUID | None


class InvoicePaymentCreate(BaseModel):
    amount_usd: Decimal = Field(..., gt=Decimal("0"))
    paid_at: datetime | None = None
    payment_method: str = Field(default="ach_manual", max_length=40)
    reference: str | None = Field(default=None, max_length=120)
    notes: str | None = None


class InvoicePaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    amount_usd: Decimal
    paid_at: datetime
    payment_method: str
    reference: str | None
    notes: str | None
    recorded_by: uuid.UUID | None


class InvoiceCreateRequest(BaseModel):
    payment_terms: str = Field(default="Net 30", max_length=60)
    due_days: int = Field(default=30, ge=0, le=365)
    include_load_rate_items: bool = True
    extra_lines: list[InvoiceLineCreate] = Field(default_factory=list)
    notes: str | None = None
    locale: Literal["en", "uz", "ru"] = "en"


class InvoiceSendRequest(BaseModel):
    recipient_email: str = Field(..., min_length=3, max_length=255)
    submission_channel: Literal["broker_email", "factor_email", "download_only"] = "broker_email"
    approved_by_dispatcher: bool = Field(
        ...,
        description="Must be explicitly true — human-in-the-loop required before sending externally.",
    )
    include_packet: bool = True
    packet_format: Literal["pdf", "zip"] = "pdf"
    locale: Literal["en", "uz", "ru"] = "en"


class InvoiceVoidRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=500)


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    load_id: uuid.UUID
    carrier_id: uuid.UUID
    broker_id: uuid.UUID | None
    invoice_number: str
    status: str
    currency: str
    payment_terms: str
    due_date: datetime | None
    issued_at: datetime
    sent_at: datetime | None
    paid_at: datetime | None
    subtotal_usd: Decimal
    total_usd: Decimal
    amount_paid_usd: Decimal
    immutable_pdf_s3_key: str | None
    immutable_pdf_sha256: str | None
    recipient_email: str | None
    submission_channel: str | None
    tax_note: str
    notes: str | None
    version: int
    lines: list[InvoiceLineResponse] = Field(default_factory=list)
    payments: list[InvoicePaymentResponse] = Field(default_factory=list)


class PacketCompletenessResponse(BaseModel):
    complete: bool
    missing_documents: list[str]
    confirmed_documents: list[str]
    packet_format: Literal["pdf", "zip"]
    sha256: str | None = None
    size_bytes: int | None = None


class AccessorialClaimCalcRequest(BaseModel):
    claim_type: Literal["detention", "layover"] = "detention"
    free_time_hours: Decimal | None = Field(default=None, ge=Decimal("0"))
    hourly_rate_usd: Decimal | None = Field(default=None, ge=Decimal("0"))
    layover_flat_rate_usd: Decimal | None = Field(default=None, ge=Decimal("0"))
    stop_sequence: int | None = Field(default=None, ge=1)


class AccessorialClaimCalcResponse(BaseModel):
    computable: bool
    claim_type: str
    amount_usd: Decimal | None
    billable_hours: Decimal | None
    total_dwell_hours: Decimal | None
    free_time_hours: Decimal | None
    hourly_rate_usd: Decimal | None
    arrival_at: datetime | None
    departure_at: datetime | None
    reason: str | None = None
    evidence_summary: str | None = None
    draft_line: InvoiceLineCreate | None = None


class AgingBucket(BaseModel):
    bucket: Literal["current_0_30", "days_31_60", "days_61_90", "over_90"]
    invoice_count: int
    outstanding_usd: Decimal


class AgingReportResponse(BaseModel):
    total_outstanding_usd: Decimal
    total_paid_usd: Decimal
    buckets: list[AgingBucket]
    generated_at: datetime
