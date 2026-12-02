"""Pydantic schemas for Public API Keys, Webhooks, and Export/Import (Step 08.8)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    scopes: list[str] = Field(..., min_length=1)
    rate_limit_per_min: int = Field(default=60, ge=1, le=600)


class ApiKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    key_prefix: str
    scopes: list[str]
    rate_limit_per_min: int
    last_used_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime


class ApiKeyCreatedResponse(ApiKeyResponse):
    raw_key: str


class WebhookEndpointCreate(BaseModel):
    url: str = Field(..., min_length=8, max_length=500)
    description: str | None = Field(default=None, max_length=255)
    events: list[str] = Field(..., min_length=1)


class WebhookEndpointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    url: str
    description: str | None
    events: list[str]
    is_active: bool
    consecutive_failures: int
    disabled_reason: str | None
    last_delivered_at: datetime | None
    created_at: datetime


class WebhookEndpointCreatedResponse(WebhookEndpointResponse):
    signing_secret: str


class WebhookDeliveryLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    endpoint_id: uuid.UUID
    event_type: str
    event_id: str
    attempt: int
    status: str
    http_status: int | None
    error_message: str | None
    next_retry_at: datetime | None
    created_at: datetime


class ExportRequest(BaseModel):
    entity: Literal["loads", "brokers", "invoices"]
    format: Literal["csv", "json"] = "csv"
    limit: int = Field(default=1000, ge=1, le=20000)


class ExportResponse(BaseModel):
    entity: str
    format: str
    row_count: int
    async_job_queued: bool = False
    content: str | None = None


class ImportRequest(BaseModel):
    entity: Literal["loads", "brokers"]
    csv_content: str = Field(..., min_length=1, max_length=2_000_000)
    dry_run: bool = True


class ImportRowIssue(BaseModel):
    row_number: int
    error: str


class ImportResponse(BaseModel):
    entity: str
    dry_run: bool
    total_rows: int
    valid_rows: int
    created_rows: int
    errors: list[ImportRowIssue]
    preview: list[dict[str, Any]]
