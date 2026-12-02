"""Commercial Highway Routing and Distance Matrix Service."""

from __future__ import annotations

import math
from dataclasses import dataclass

import httpx

from app.core.config import get_settings

# Major freight hub geographic coordinates (lat, lon) for gazetteer routing
US_CITY_COORDINATES: dict[str, tuple[float, float]] = {
    "chicago, il": (41.8781, -87.6298),
    "dallas, tx": (32.7767, -96.7970),
    "atlanta, ga": (33.7490, -84.3880),
    "miami, fl": (25.7617, -80.1918),
    "houston, tx": (29.7604, -95.3698),
    "denver, co": (39.7392, -104.9903),
    "columbus, oh": (39.9612, -82.9988),
    "memphis, tn": (35.1495, -90.0490),
    "indianapolis, in": (39.7684, -86.1581),
    "charlotte, nc": (35.2271, -80.8431),
    "los angeles, ca": (34.0522, -118.2437),
    "phoenix, az": (33.4484, -112.0740),
    "philadelphia, pa": (39.9526, -75.1652),
    "cleveland, oh": (41.4993, -81.6944),
    "detroit, mi": (42.3314, -83.0458),
    "nashville, tn": (36.1627, -86.7816),
    "seattle, wa": (47.6062, -122.3321),
    "portland, or": (45.5152, -122.6784),
    "kansas city, mo": (39.0997, -94.5786),
    "st. louis, mo": (38.6270, -90.1994),
}

# Average highway circuity factor for North American freight networks (actual road miles / great circle miles)
HIGHWAY_CIRCUITY_FACTOR = 1.22


def haversine_miles(coord1: tuple[float, float], coord2: tuple[float, float]) -> float:
    """Computes great-circle distance between two GPS coordinates in miles."""
    lat1, lon1 = math.radians(coord1[0]), math.radians(coord1[1])
    lat2, lon2 = math.radians(coord2[0]), math.radians(coord2[1])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    radius_earth_miles = 3958.8
    return radius_earth_miles * c


@dataclass(frozen=True)
class RouteResult:
    loaded_miles: int | None
    deadhead_miles: int
    total_miles: int | None
    source: str
    is_estimated: bool


class RoutingService:
    """Calculates loaded and deadhead highway miles with fallback to null on unknown locations."""

    def resolve_city_coords(self, city: str | None, state: str | None) -> tuple[float, float] | None:
        if not city or not state:
            return None
        key = f"{city.strip().lower()}, {state.strip().lower()}"
        return US_CITY_COORDINATES.get(key)

    def calculate_route(
        self,
        origin_city: str | None,
        origin_state: str | None,
        dest_city: str | None,
        dest_state: str | None,
        driver_city: str | None = None,
        driver_state: str | None = None,
        direct_miles_override: int | None = None,
    ) -> RouteResult:
        """Calculates commercial route. Missing origin/dest returns loaded_miles=None."""
        if direct_miles_override is not None and direct_miles_override > 0:
            return RouteResult(
                loaded_miles=direct_miles_override,
                deadhead_miles=0,
                total_miles=direct_miles_override,
                source="load_direct_miles",
                is_estimated=False,
            )

        orig_coords = self.resolve_city_coords(origin_city, origin_state)
        dest_coords = self.resolve_city_coords(dest_city, dest_state)

        # If locations cannot be resolved, distance is strictly None (never invent a fake number)
        if not orig_coords or not dest_coords:
            return RouteResult(
                loaded_miles=None,
                deadhead_miles=0,
                total_miles=None,
                source="unresolved_location",
                is_estimated=False,
            )

        osrm_base = get_settings().osrm_base_url.strip().rstrip("/")
        if osrm_base:
            try:
                loaded_osrm = self._osrm_miles(orig_coords, dest_coords, osrm_base)
                dh_osrm = 0
                if driver_city and driver_state:
                    driver_coords = self.resolve_city_coords(driver_city, driver_state)
                    if driver_coords:
                        dh_osrm = self._osrm_miles(driver_coords, orig_coords, osrm_base)
                return RouteResult(
                    loaded_miles=loaded_osrm,
                    deadhead_miles=dh_osrm,
                    total_miles=loaded_osrm + dh_osrm,
                    source="osrm_highway",
                    is_estimated=False,
                )
            except Exception:
                pass

        gc_distance = haversine_miles(orig_coords, dest_coords)
        loaded_miles = int(round(gc_distance * HIGHWAY_CIRCUITY_FACTOR))

        # Deadhead calculation from driver location
        deadhead_miles = 0
        if driver_city and driver_state:
            driver_coords = self.resolve_city_coords(driver_city, driver_state)
            if driver_coords:
                dh_distance = haversine_miles(driver_coords, orig_coords)
                deadhead_miles = int(round(dh_distance * HIGHWAY_CIRCUITY_FACTOR))

        total_miles = loaded_miles + deadhead_miles

        return RouteResult(
            loaded_miles=loaded_miles,
            deadhead_miles=deadhead_miles,
            total_miles=total_miles,
            source="gazetteer_highway_circuity",
            is_estimated=True,
        )

    def _osrm_miles(self, p1: tuple[float, float], p2: tuple[float, float], osrm_base: str) -> int:
        url = f"{osrm_base}/route/v1/driving/{p1[1]},{p1[0]};{p2[1]},{p2[0]}"
        with httpx.Client(timeout=4.0) as client:
            resp = client.get(url, params={"overview": "false"})
            resp.raise_for_status()
            data = resp.json()
        routes = data.get("routes") or []
        if not routes:
            raise ValueError("No OSRM route returned")
        return max(1, int(round(float(routes[0]["distance"]) / 1609.344)))
