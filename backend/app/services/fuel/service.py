"""Diesel Fuel Price Service via Live U.S. EIA Open Data API (Step 06 / Z4).

Never fabricates prices or provenance: returns None + source='unavailable' if key/API fails.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import UTC, datetime

import httpx
import structlog

from app.core.config import get_settings

logger = structlog.get_logger(__name__)

_EIA_CACHE: dict[str, tuple[float, float, str, datetime]] = {}
_CACHE_TTL_SECONDS = 6 * 3600


@dataclass(frozen=True)
class FuelPriceRecord:
    price_per_gallon: float | None
    region: str
    effective_date: str
    source: str
    retrieved_at: datetime | None = None
    captured_at: datetime | None = None
    is_stale: bool = False


DieselPriceRecord = FuelPriceRecord


class FuelPriceService:
    """Fetches real U.S. EIA weekly retail diesel prices with tenant override and TTL cache."""

    EIA_URL = "https://api.eia.gov/v2/petroleum/pri/gnd/data/"

    def __init__(
        self,
        tenant_override_price: float | None = None,
        api_key: str | None = None,
    ) -> None:
        self.tenant_override_price = tenant_override_price
        self.api_key = api_key if api_key is not None else get_settings().eia_api_key

    def get_current_fuel_price(self, region: str = "US_NATIONAL") -> FuelPriceRecord:
        """Return tenant override, cached/live EIA diesel price, or unavailable (never fake)."""
        now = datetime.now(UTC)

        if self.tenant_override_price is not None and self.tenant_override_price > 0:
            return FuelPriceRecord(
                price_per_gallon=round(self.tenant_override_price, 3),
                region=region,
                effective_date=now.date().isoformat(),
                source="tenant_override",
                retrieved_at=now,
                is_stale=False,
            )

        cached = _EIA_CACHE.get(region)
        if cached is not None:
            price, cached_ts, period, retrieved_at = cached
            if (time.monotonic() - cached_ts) < _CACHE_TTL_SECONDS:
                return FuelPriceRecord(
                    price_per_gallon=price,
                    region=region,
                    effective_date=period,
                    source="us_eia_open_data",
                    retrieved_at=retrieved_at,
                    is_stale=False,
                )

        if not self.api_key or not self.api_key.strip():
            return FuelPriceRecord(
                price_per_gallon=None,
                region=region,
                effective_date="",
                source="unavailable",
                retrieved_at=now,
                is_stale=True,
            )

        params = {
            "api_key": self.api_key,
            "frequency": "weekly",
            "data[0]": "value",
            "facets[product][]": "EPD2D",
            "facets[duoarea][]": "NUS" if region == "US_NATIONAL" else region,
            "sort[0][column]": "period",
            "sort[0][direction]": "desc",
            "length": "1",
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.get(self.EIA_URL, params=params)
                resp.raise_for_status()
                payload = resp.json()
            rows = payload.get("response", {}).get("data", [])
            if not rows:
                raise ValueError("Empty EIA data response")
            row = rows[0]
            price = round(float(row["value"]), 3)
            period = str(row.get("period") or now.date().isoformat())
            _EIA_CACHE[region] = (price, time.monotonic(), period, now)
            return FuelPriceRecord(
                price_per_gallon=price,
                region=region,
                effective_date=period,
                source="us_eia_open_data",
                retrieved_at=now,
                is_stale=False,
            )
        except Exception as exc:
            logger.warning("eia_fuel_fetch_failed", error=str(exc), region=region)
            if cached is not None:
                price, _, period, retrieved_at = cached
                return FuelPriceRecord(
                    price_per_gallon=price,
                    region=region,
                    effective_date=period,
                    source="us_eia_open_data_stale_cache",
                    retrieved_at=retrieved_at,
                    is_stale=True,
                )
            return FuelPriceRecord(
                price_per_gallon=None,
                region=region,
                effective_date="",
                source="unavailable",
                retrieved_at=now,
                is_stale=True,
            )
