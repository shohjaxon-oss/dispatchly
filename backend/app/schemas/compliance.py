"""Pydantic schemas for Carrier Compliance Vault & Expiry Monitoring (Step 08.4)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ComplianceCategoryLiteral = Literal[
    "authority_letter",
    "insurance_coi",
    "w9",
    "notice_of_assignment",
    "driver_cdl",
    "driver_med_card",
    "other",
]


class ComplianceDocConfirmRequest(BaseModel):
    confirmed_expiry_date: datetime | None = None
    confirmed_policy_number: str | None = Field(default=None, max_length=120)
    notes: str | None = None


class ComplianceDocResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    carrier_id: uuid.UUID
    driver_id: uuid.UUID | None
    doc_category: str
    version: int
    is_current_version: bool
    original_filename: str
    mime_type: str
    file_size_bytes: int
    sha256_hash: str
    proposed_expiry_date: datetime | None
    proposed_policy_number: str | None
    confirmed_expiry_date: datetime | None
    confirmed_policy_number: str | None
    confirmation_status: str
    confirmed_at: datetime | None
    is_sensitive_driver_cred: bool
    privacy_notice: str | None
    retention_until: datetime | None
    alerted_offsets: list[int]
    download_url: str | None = None


class CompliancePolicyUpdate(BaseModel):
    alert_offsets_days: list[int] = Field(default_factory=lambda: [30, 14, 7])
    retention_days: int = Field(default=2555, ge=30, le=3650)
    enable_driver_credentials: bool = False
    fmcsa_recheck_interval_hours: int = Field(default=24, ge=1, le=720)


class CompliancePolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    organization_id: uuid.UUID
    alert_offsets_days: list[int]
    retention_days: int
    enable_driver_credentials: bool
    fmcsa_recheck_interval_hours: int
    last_fmcsa_recheck_at: datetime | None


class ExpiringItemResponse(BaseModel):
    document_id: uuid.UUID
    carrier_id: uuid.UUID
    doc_category: str
    original_filename: str
    confirmed_expiry_date: datetime
    days_remaining: int
    matched_offset: int | None = None


def _default_packet_categories() -> list[ComplianceCategoryLiteral]:
    return [
        "authority_letter",
        "insurance_coi",
        "w9",
        "notice_of_assignment",
    ]


class CarrierPacketRequest(BaseModel):
    carrier_id: uuid.UUID
    broker_name: str = Field(..., min_length=1, max_length=255)
    broker_email: str | None = Field(default=None, max_length=255)
    approved_by_dispatcher: bool = False
    send_via_email: bool = False
    categories: list[ComplianceCategoryLiteral] = Field(
        default_factory=_default_packet_categories
    )


class CarrierPacketResponse(BaseModel):
    complete: bool
    missing_categories: list[str]
    included_documents: list[str]
    sha256: str | None = None
    size_bytes: int | None = None
    queued_for_delivery: bool = False


class CarrierMonitorCheckResponse(BaseModel):
    carrier_id: uuid.UUID
    mc_number: str | None
    previous_status: str | None
    new_status: str
    status_changed: bool
    alert_emitted: bool
