"""Pydantic schemas for Next-Load Deadhead Assistant (Step 08.6)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class NextLoadRecommendRequest(BaseModel):
    driver_id: uuid.UUID | None = None
    available_from_city: str | None = None
    available_from_state: str | None = None
    available_from_lat: float | None = Field(default=None, ge=-90, le=90)
    available_from_lon: float | None = Field(default=None, ge=-180, le=180)
    available_at: datetime | None = None
    max_deadhead_miles: int = Field(default=250, ge=10, le=1500)
    window_hours: int = Field(default=48, ge=1, le=240)
    diesel_price_per_gal: float | None = Field(default=None, gt=0)
    driver_available_hours_manual: float | None = Field(
        default=None,
        ge=0,
        le=70,
        description="Optional dispatcher-entered hours; system NEVER models or validates HOS compliance.",
    )


class CandidateLoadRecommendation(BaseModel):
    load_id: uuid.UUID
    reference_numbers: list[str]
    origin: str
    destination: str
    equipment_type: str
    pickup_window_start: datetime | None
    pickup_window_end: datetime | None
    deadhead_miles: int | None
    loaded_miles: int | None
    gross_rate_usd: float | None
    estimated_net_profit_usd: float | None
    net_rpm: float | None
    appointment_feasible: bool | None
    broker_name: str | None
    broker_verification_status: str
    confidence: Literal["high", "medium", "low"]
    assumptions: list[str]
    missing_inputs: list[str]
    action_draft_only: bool = True


class NextLoadRecommendResponse(BaseModel):
    hos_evaluated: Literal[False] = False
    hos_disclaimer: str = (
        "HOS not evaluated — dispatcher must verify driver Hours of Service compliance manually."
    )
    driver_available_hours_manual: float | None
    driver_position_source: Literal[
        "driver_ping_gps",
        "active_delivery_stop",
        "manual_dispatcher_input",
        "missing",
    ]
    available_from_at: datetime
    recommendations: list[CandidateLoadRecommendation]


class DraftNextLoadRequest(BaseModel):
    load_id: uuid.UUID
    driver_id: uuid.UUID
    dispatcher_confirmed: bool = False
    notes: str | None = None


class DraftNextLoadResponse(BaseModel):
    status: Literal["draft_created"]
    load_id: uuid.UUID
    driver_id: uuid.UUID
    requires_dispatcher_confirmation: bool = True
    hos_evaluated: Literal[False] = False
    hos_disclaimer: str = (
        "HOS not evaluated — dispatcher must confirm Hours of Service compliance before dispatch."
    )
