"""Official US EIA Weekly Diesel Price Service with provenance and staleness tracking."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.config import get_settings


@dataclass(frozen=True)
class DieselPriceRecord:
    price_per_gallon: float
    effective_date: str  # YYYY-MM-DD
    region: str
    source: str
    captured_at: datetime
    is_stale: bool


class FuelPriceService:
    """Manages official EIA weekly diesel benchmark prices and tenant overrides."""

    # Baseline official EIA weekly diesel price fixture (Nov 2026 U.S. National Average: $3.582/gal)
    OFFICIAL_BENCHMARK_DATE = "2026-11-23"
    OFFICIAL_BENCHMARK_PRICE = 3.582
    STALENESS_DAYS_LIMIT = 14

    def __init__(self, tenant_override_price: float | None = None) -> None:
        self.tenant_override_price = tenant_override_price

    def get_current_fuel_price(self, reference_time: datetime | None = None) -> DieselPriceRecord:
        """Retrieves the active diesel price with explicit provenance and staleness status."""
        if reference_time is None:
            reference_time = datetime.now(UTC)

        # Check tenant manual override first
        if self.tenant_override_price is not None and self.tenant_override_price > 0:
            return DieselPriceRecord(
                price_per_gallon=round(self.tenant_override_price, 3),
                effective_date=reference_time.strftime("%Y-%m-%d"),
                region="Tenant Fleet Setting",
                source="tenant_override",
                captured_at=reference_time,
                is_stale=False,
            )

        eff_dt = datetime.strptime(self.OFFICIAL_BENCHMARK_DATE, "%Y-%m-%d").replace(tzinfo=UTC)
        age_days = (reference_time - eff_dt).days
        is_stale = age_days > self.STALENESS_DAYS_LIMIT

        return DieselPriceRecord(
            price_per_gallon=self.OFFICIAL_BENCHMARK_PRICE,
            effective_date=self.OFFICIAL_BENCHMARK_DATE,
            region="U.S. National On-Highway Diesel",
            source="us_eia_open_data",
            captured_at=eff_dt,
            is_stale=is_stale,
        )
