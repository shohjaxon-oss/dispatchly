"""Pydantic v2 schemas for Inbound Email, Messages, Files, and Ingestion Jobs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class InboundAddressCreate(BaseModel):
    carrier_id: uuid.UUID | None = None
    description: str | None = None
    allowed_domains: list[str] | None = None
    daily_quota: int = Field(default=500, ge=10, le=10000)


class InboundAddressResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    carrier_id: uuid.UUID | None
    token: str
    email_address: str
    local_part: str
    description: str | None
    is_active: bool
    allowed_domains: list[str] | None
    daily_quota: int
    messages_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AttachmentResponse(BaseModel):
    id: uuid.UUID
    filename: str
    content_type: str
    size_bytes: int
    sha256_hash: str
    extraction_status: str
    extracted_text: str | None = None
    ocr_confidence: float | None = None
    page_count: int | None = None
    download_url: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    inbound_address_id: uuid.UUID | None
    carrier_id: uuid.UUID | None
    load_id: uuid.UUID | None
    channel: str
    status: str
    stage: str
    sender: str
    recipient: str
    subject: str
    clean_text: str
    snippet: str
    thread_key: str | None
    spf_result: str | None
    dkim_result: str | None
    dmarc_result: str | None
    is_quarantined: bool
    quarantine_reason: str | None
    extra_metadata: dict[str, Any]
    attachments: list[AttachmentResponse] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(new|processing|needs_review|linked|ignored|failed)$")
    carrier_id: uuid.UUID | None = None
    load_id: uuid.UUID | None = None


class PasteMessageRequest(BaseModel):
    carrier_id: uuid.UUID | None = None
    load_id: uuid.UUID | None = None
    subject: str = Field(default="Pasted Load Details", max_length=255)
    content: str = Field(min_length=5, max_length=100_000)


class IngestionJobResponse(BaseModel):
    id: uuid.UUID
    message_id: uuid.UUID
    attachment_id: uuid.UUID | None
    stage: str
    status: str
    attempts: int
    max_attempts: int
    last_error: str | None
    execution_time_ms: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PostmarkInboundAttachment(BaseModel):
    Name: str
    Content: str  # Base64
    ContentType: str
    ContentLength: int


class PostmarkInboundWebhook(BaseModel):
    From: str
    To: str
    Subject: str = ""
    TextBody: str | None = None
    HtmlBody: str | None = None
    MessageID: str | None = None
    InReplyTo: str | None = None
    References: str | None = None
    SPF: str | None = None
    DKIM: str | None = None
    Date: str | None = None
    Attachments: list[PostmarkInboundAttachment] = []
