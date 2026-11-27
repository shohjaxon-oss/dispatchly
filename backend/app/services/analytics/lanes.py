"""Tenant Historical Lane and Rate Analytics Service (Step 06).

Strictly derives rate distributions from tenant's own historical loads.
Applies minimum sample threshold (N >= 3) to prevent false statistical confidence.
Never invents synthetic national averages or mock rates.
"""

from __future__ import annotations

import datetime
import math
import statistics
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.domain import Load
from app.schemas.analytics import BrokerRateSummary, LaneDetailResponse, LaneSummary
from app.services.routing.service import RoutingService

COMMITTED_STATUSES = {
    "booked",
    "picked_up",
    "in_transit",
    "delivered",
    "invoiced",
    "paid",
}

MIN_SAMPLE_THRESHOLD = 3


class LaneAnalyticsService:
    """Computes transparent rate statistics strictly from tenant historical loads."""

    def __init__(self, db: AsyncSession, routing_service: RoutingService | None = None) -> None:
        self.db = db
        self.routing_service = routing_service or RoutingService()

    async def get_lane_summaries(
        self,
        org_id: uuid.UUID,
        lookback_days: int = 90,
    ) -> list[LaneSummary]:
        loads = await self._fetch_tenant_loads(org_id, lookback_days)
        lanes_map: dict[tuple[str, str], list[dict[str, Any]]] = {}

        for load in loads:
            lane_key = self._extract_lane_key(load)
            if not lane_key:
                continue
            rate = self._extract_total_rate(load)
            if rate is None or rate <= 0:
                continue

            miles = self._estimate_miles(load)
            lanes_map.setdefault(lane_key, []).append({
                "rate": rate,
                "miles": miles,
                "created_at": load.created_at,
            })

        summaries: list[LaneSummary] = []
        for (origin, dest), records in lanes_map.items():
            summary = self._build_summary(origin, dest, records)
            summaries.append(summary)

        # Sort by sample size descending, then lane
        summaries.sort(key=lambda s: (s.sample_size, s.origin_state, s.dest_state), reverse=True)
        return summaries

    async def get_lane_detail(
        self,
        org_id: uuid.UUID,
        origin_state: str,
        dest_state: str,
        lookback_days: int = 90,
    ) -> LaneDetailResponse:
        origin_upper = origin_state.strip().upper()
        dest_upper = dest_state.strip().upper()

        loads = await self._fetch_tenant_loads(org_id, lookback_days)
        matching_records: list[dict[str, Any]] = []

        for load in loads:
            lane_key = self._extract_lane_key(load)
            if lane_key == (origin_upper, dest_upper):
                rate = self._extract_total_rate(load)
                if rate is not None and rate > 0:
                    miles = self._estimate_miles(load)
                    matching_records.append({
                        "load_id": str(load.id),
                        "rate": rate,
                        "miles": miles,
                        "created_at": load.created_at.isoformat() if load.created_at else None,
                        "status": load.status,
                    })

        rates = [r["rate"] for r in matching_records]
        n = len(rates)
        insufficient = n < MIN_SAMPLE_THRESHOLD

        if insufficient:
            return LaneDetailResponse(
                origin_state=origin_upper,
                dest_state=dest_upper,
                sample_size=n,
                insufficient_data=True,
                lookback_days=lookback_days,
                median_rate=None,
                p25_rate=None,
                p75_rate=None,
                min_rate=round(min(rates), 2) if rates else None,
                max_rate=round(max(rates), 2) if rates else None,
                avg_rpm=None,
                loads=matching_records,
                source="tenant_history",
                note=f"Insufficient historical data: {n} load(s) found in {lookback_days}d window (threshold: {MIN_SAMPLE_THRESHOLD}).",
            )

        rates_sorted = sorted(rates)
        median_val = round(float(statistics.median(rates_sorted)), 2)
        min_val = round(float(rates_sorted[0]), 2)
        max_val = round(float(rates_sorted[-1]), 2)

        # Percentiles
        if n >= 4:
            q = statistics.quantiles(rates_sorted, n=4)
            p25_val = round(float(q[0]), 2)
            p75_val = round(float(q[2]), 2)
        else:
            p25_val = min_val
            p75_val = max_val

        # Average RPM where miles available
        rpm_values: list[float] = []
        for r in matching_records:
            m = r.get("miles")
            if m and m > 0:
                rpm_values.append(r["rate"] / m)
        avg_rpm = round(statistics.mean(rpm_values), 2) if rpm_values else None

        return LaneDetailResponse(
            origin_state=origin_upper,
            dest_state=dest_upper,
            sample_size=n,
            insufficient_data=False,
            lookback_days=lookback_days,
            median_rate=median_val,
            p25_rate=p25_val,
            p75_rate=p75_val,
            min_rate=min_val,
            max_rate=max_val,
            avg_rpm=avg_rpm,
            loads=matching_records,
            source="tenant_history",
            note=f"Computed from {n} verified tenant shipments in past {lookback_days} days.",
        )

    async def get_broker_rates(
        self,
        org_id: uuid.UUID,
        broker_id: uuid.UUID,
        lookback_days: int = 180,
    ) -> BrokerRateSummary:
        loads = await self._fetch_tenant_loads(org_id, lookback_days)
        broker_loads = [l for l in loads if l.broker_id == broker_id]

        rates: list[float] = []
        last_date = None
        last_rate = None

        # Sort by updated_at / created_at descending
        sorted_loads = sorted(broker_loads, key=lambda x: x.created_at or datetime.datetime.min, reverse=True)
        for load in sorted_loads:
            rate = self._extract_total_rate(load)
            if rate is not None and rate > 0:
                rates.append(rate)
                if last_date is None:
                    last_date = load.created_at
                    last_rate = rate

        n = len(rates)
        insufficient = n < MIN_SAMPLE_THRESHOLD

        return BrokerRateSummary(
            broker_id=broker_id,
            sample_size=n,
            insufficient_data=insufficient,
            avg_rate=round(statistics.mean(rates), 2) if rates else None,
            min_rate=round(min(rates), 2) if rates else None,
            max_rate=round(max(rates), 2) if rates else None,
            last_rate=round(last_rate, 2) if last_rate is not None else None,
            last_booked_date=last_date,
            source="tenant_history",
        )

    async def _fetch_tenant_loads(self, org_id: uuid.UUID, lookback_days: int) -> list[Load]:
        cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=lookback_days)
        stmt = (
            select(Load)
            .where(
                Load.organization_id == org_id,
                Load.deleted_at.is_(None),
                Load.status.in_(COMMITTED_STATUSES),
                Load.created_at >= cutoff,
            )
            .options(
                selectinload(Load.stops),
                selectinload(Load.rate_items),
            )
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    def _extract_lane_key(self, load: Load) -> tuple[str, str] | None:
        if not load.stops:
            return None
        sorted_stops = sorted(load.stops, key=lambda s: s.stop_sequence)
        pickups = [s for s in sorted_stops if s.stop_type == "pickup"]
        deliveries = [s for s in sorted_stops if s.stop_type == "delivery"]

        if not pickups or not deliveries:
            if len(sorted_stops) >= 2:
                origin_st = sorted_stops[0].state.strip().upper()
                dest_st = sorted_stops[-1].state.strip().upper()
                return (origin_st, dest_st)
            return None

        origin_st = pickups[0].state.strip().upper()
        dest_st = deliveries[-1].state.strip().upper()
        if origin_st and dest_st:
            return (origin_st, dest_st)
        return None

    def _extract_total_rate(self, load: Load) -> float | None:
        if load.rate_items:
            tot = sum(float(item.amount) for item in load.rate_items if item.amount is not None)
            if tot > 0:
                return tot
        if load.target_rate is not None:
            return float(load.target_rate)
        return None

    def _estimate_miles(self, load: Load) -> int | None:
        if not load.stops or len(load.stops) < 2:
            return None
        sorted_stops = sorted(load.stops, key=lambda s: s.stop_sequence)
        p = sorted_stops[0]
        d = sorted_stops[-1]
        route = self.routing_service.calculate_route(
            origin_city=p.city,
            origin_state=p.state,
            dest_city=d.city,
            dest_state=d.state,
        )
        return route.loaded_miles

    def _build_summary(
        self,
        origin: str,
        dest: str,
        records: list[dict[str, Any]],
    ) -> LaneSummary:
        rates = [r["rate"] for r in records]
        dates = [r["created_at"] for r in records if r.get("created_at")]
        n = len(rates)
        insufficient = n < MIN_SAMPLE_THRESHOLD

        if insufficient:
            return LaneSummary(
                origin_state=origin,
                dest_state=dest,
                sample_size=n,
                insufficient_data=True,
                min_rate=round(min(rates), 2) if rates else None,
                max_rate=round(max(rates), 2) if rates else None,
                earliest_date=min(dates) if dates else None,
                latest_date=max(dates) if dates else None,
                source="tenant_history",
            )

        rates_sorted = sorted(rates)
        median_val = round(float(statistics.median(rates_sorted)), 2)
        min_val = round(float(rates_sorted[0]), 2)
        max_val = round(float(rates_sorted[-1]), 2)

        if n >= 4:
            q = statistics.quantiles(rates_sorted, n=4)
            p25_val = round(float(q[0]), 2)
            p75_val = round(float(q[2]), 2)
        else:
            p25_val = min_val
            p75_val = max_val

        rpm_values: list[float] = []
        for r in records:
            m = r.get("miles")
            if m and m > 0:
                rpm_values.append(r["rate"] / m)
        avg_rpm = round(statistics.mean(rpm_values), 2) if rpm_values else None

        return LaneSummary(
            origin_state=origin,
            dest_state=dest,
            sample_size=n,
            insufficient_data=False,
            median_rate=median_val,
            p25_rate=p25_val,
            p75_rate=p75_val,
            min_rate=min_val,
            max_rate=max_val,
            avg_rpm=avg_rpm,
            earliest_date=min(dates) if dates else None,
            latest_date=max(dates) if dates else None,
            source="tenant_history",
        )
