"""Pydantic schemas for Broker Verification and Fraud Signals (Step 06)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class VerificationSignalResponse(BaseModel):
    id: uuid.UUID
    rule_id: str
    severity: str
    title: str
    description: str
    evidence_data: dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BrokerVerificationResponse(BaseModel):
    id: uuid.UUID
    broker_id: uuid.UUID
    status: str
    legal_name: str | None
    dba_name: str | None
    mc_number: str | None
    dot_number: str | None
    authority_status: str
    operating_type: str
    bond_status: str
    bond_amount: float | None
    bond_underwriter: str | None
    safety_rating: str
    source: str
    endpoint: str
    retrieved_at: datetime
    is_manual_override: bool
    override_reason: str | None
    signals: list[VerificationSignalResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ManualOverrideRequest(BaseModel):
    status: str = Field(..., pattern="^(verified|not_authorized|needs_review)$")
    reason: str = Field(..., min_length=10, max_length=500)
