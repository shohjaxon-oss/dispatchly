"""Schemas for Tenant Historical Lane & Market Analytics (Step 06)."""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LaneSummary(BaseModel):
    origin_state: str
    dest_state: str
    sample_size: int
    insufficient_data: bool
    median_rate: float | None = None
    p25_rate: float | None = None
    p75_rate: float | None = None
    min_rate: float | None = None
    max_rate: float | None = None
    avg_rpm: float | None = None
    earliest_date: datetime.datetime | None = None
    latest_date: datetime.datetime | None = None
    source: str = "tenant_history"

    model_config = ConfigDict(from_attributes=True)


class LaneDetailResponse(BaseModel):
    origin_state: str
    dest_state: str
    sample_size: int
    insufficient_data: bool
    lookback_days: int
    median_rate: float | None = None
    p25_rate: float | None = None
    p75_rate: float | None = None
    min_rate: float | None = None
    max_rate: float | None = None
    avg_rpm: float | None = None
    loads: list[dict[str, Any]] = Field(default_factory=list)
    source: str = "tenant_history"
    note: str

    model_config = ConfigDict(from_attributes=True)


class BrokerRateSummary(BaseModel):
    broker_id: uuid.UUID
    sample_size: int
    insufficient_data: bool
    avg_rate: float | None = None
    min_rate: float | None = None
    max_rate: float | None = None
    last_rate: float | None = None
    last_booked_date: datetime.datetime | None = None
    source: str = "tenant_history"

    model_config = ConfigDict(from_attributes=True)
