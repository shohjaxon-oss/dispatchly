"""Pydantic schemas for Extraction API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ExtractionPreviewRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, max_length=50000)


class ExtractionUpdateRequest(BaseModel):
    extracted_data: dict[str, Any] | None = None
    status: str | None = None
    needs_review: bool | None = None


class ExtractionApproveRequest(BaseModel):
    create_load: bool = True
    carrier_id: uuid.UUID | None = None


class DraftApproveRequest(BaseModel):
    draft_key: str = Field(..., pattern="^(interest|counter|decline)$")
    recipient_email: str | None = None


class ExtractionResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    message_id: uuid.UUID | None
    load_id: uuid.UUID | None
    raw_text: str
    message_type: str
    extracted_data: dict[str, Any]
    confidence_scores: dict[str, float]
    evidence_spans: list[dict[str, Any]]
    status: str
    needs_review: bool
    reviewed_by_id: uuid.UUID | None
    reviewed_at: datetime | None
    draft_data: dict[str, Any] | None
    draft_approved: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
