"""Driver ETA Calculation Service (Step 07).

Computes estimated arrival times strictly from verified GPS coordinates and highway routing.
Explicitly returns 'ETA unavailable' with reasons when coordinates or routing cannot be resolved.
Never fabricates optimistic or speculative arrival times.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Any

from app.services.routing.service import HIGHWAY_CIRCUITY_FACTOR, haversine_miles

# Commercial freight average transit speed (accounting for Hours of Service and highway traffic)
AVERAGE_COMMERCIAL_SPEED_MPH = 50.0


@dataclass(frozen=True)
class ETAResult:
    status: str  # "available" | "unavailable"
    estimated_arrival_utc: datetime.datetime | None
    remaining_miles: int | None
    estimated_transit_minutes: int | None
    driver_delay_minutes: int
    inputs: dict[str, Any]
    reason: str | None = None


class DriverETAService:
    """Calculates objective ETAs from real position fixes and stop coordinates."""

    def calculate_eta(
        self,
        driver_lat: float | None,
        driver_lon: float | None,
        dest_lat: float | None,
        dest_lon: float | None,
        current_time: datetime.datetime | None = None,
        driver_delay_minutes: int = 0,
    ) -> ETAResult:
        now = current_time or datetime.datetime.now(datetime.timezone.utc)
        driver_delay_minutes = max(0, driver_delay_minutes)

        inputs = {
            "driver_coords": (driver_lat, driver_lon) if (driver_lat is not None and driver_lon is not None) else None,
            "dest_coords": (dest_lat, dest_lon) if (dest_lat is not None and dest_lon is not None) else None,
            "calculated_at": now.isoformat(),
            "average_speed_mph": AVERAGE_COMMERCIAL_SPEED_MPH,
            "delay_minutes": driver_delay_minutes,
        }

        if driver_lat is None or driver_lon is None:
            return ETAResult(
                status="unavailable",
                estimated_arrival_utc=None,
                remaining_miles=None,
                estimated_transit_minutes=None,
                driver_delay_minutes=driver_delay_minutes,
                inputs=inputs,
                reason="Driver GPS coordinates unavailable.",
            )

        if dest_lat is None or dest_lon is None:
            return ETAResult(
                status="unavailable",
                estimated_arrival_utc=None,
                remaining_miles=None,
                estimated_transit_minutes=None,
                driver_delay_minutes=driver_delay_minutes,
                inputs=inputs,
                reason="Destination stop coordinates unresolved.",
            )

        gc_dist = haversine_miles((driver_lat, driver_lon), (dest_lat, dest_lon))
        road_miles = int(round(gc_dist * HIGHWAY_CIRCUITY_FACTOR))

        # Hours = miles / speed
        transit_hours = road_miles / AVERAGE_COMMERCIAL_SPEED_MPH
        transit_minutes = int(round(transit_hours * 60)) + driver_delay_minutes

        eta_time = now + datetime.timedelta(minutes=transit_minutes)

        return ETAResult(
            status="available",
            estimated_arrival_utc=eta_time,
            remaining_miles=road_miles,
            estimated_transit_minutes=transit_minutes,
            driver_delay_minutes=driver_delay_minutes,
            inputs=inputs,
            reason=None,
        )
