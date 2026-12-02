"""Pydantic schemas for Saved Lane Radar and Broker Scorecards (Step 08.5)."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SavedLaneSearchCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    origin_states: list[str] = Field(default_factory=list)
    dest_states: list[str] = Field(default_factory=list)
    equipment_types: list[str] = Field(default_factory=list)
    min_rpm: Decimal | None = Field(default=None, ge=Decimal("0"))
    broker_ids: list[uuid.UUID] = Field(default_factory=list)
    window_days: int = Field(default=7, ge=1, le=90)


class SavedLaneSearchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    origin_states: list[str]
    dest_states: list[str]
    equipment_types: list[str]
    min_rpm: Decimal | None
    broker_ids: list[str]
    window_days: int
    is_active: bool
    created_at: datetime


class LaneMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    saved_search_id: uuid.UUID
    saved_search_name: str | None = None
    load_id: uuid.UUID
    rpm_computed: Decimal | None
    explanation: list[str]
    matched_at: datetime


class ScorecardMetric(BaseModel):
    name: str
    value: float | None
    unit: str
    n: int
    min_sample_size: int
    period_days: int
    status: Literal["computed", "insufficient_data"]
    explanation: str


class BrokerScorecardResponse(BaseModel):
    broker_id: uuid.UUID
    broker_name: str
    period_days: int
    min_sample_size: int
    total_loads_together: int
    metrics: list[ScorecardMetric]
    generated_at: datetime
