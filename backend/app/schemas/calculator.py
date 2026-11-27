"""Pydantic schemas for Profit Calculator API."""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProfitCalculationRequest(BaseModel):
    load_id: uuid.UUID | None = None
    gross_rate_usd: float | None = Field(None, ge=0)
    loaded_miles: int | None = Field(None, ge=0)
    deadhead_miles: int = Field(0, ge=0)
    diesel_price_per_gal: float | None = Field(None, ge=0)
    truck_mpg: float = Field(6.5, ge=1.0, le=15.0)
    other_cost_per_mile: float = Field(0.45, ge=0)
    target_min_rpm: float = Field(2.10, ge=0)
    target_margin_pct: float = Field(15.0, ge=0)


class ProfitCalculationResponse(BaseModel):
    gross_rate_usd: float | None
    loaded_miles: int | None
    deadhead_miles: int
    total_miles: int | None
    gross_rpm: float | None
    all_in_rpm: float | None
    diesel_price_per_gal: float | None
    truck_mpg: float
    fuel_gallons: float | None
    est_fuel_cost: float | None
    other_cost_per_mile: float
    est_other_cost: float | None
    total_cost: float | None
    net_profit: float | None
    net_rpm: float | None
    margin_pct: float | None
    verdict: str
    target_min_rpm: float
    target_margin_pct: float
    assumptions: dict[str, Any]

    model_config = ConfigDict(from_attributes=True)
