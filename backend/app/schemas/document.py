"""Pydantic schemas for Load Documents (Step 07)."""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    id: uuid.UUID
    load_id: uuid.UUID
    driver_id: uuid.UUID | None = None
    document_type: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    sha256_hash: str
    status: str
    extracted_fields: dict[str, Any] = Field(default_factory=dict)
    reviewer_notes: str | None = None
    reviewer_id: uuid.UUID | None = None
    created_via: str
    created_at: datetime.datetime
    download_url: str | None = None

    model_config = ConfigDict(from_attributes=True)


class DocumentReviewRequest(BaseModel):
    notes: str | None = None


class DocumentUploadRequest(BaseModel):
    document_type: str = Field(..., pattern="^(bol|pod|ratecon|lumper_receipt|scale_ticket|fuel_receipt|other)$")
