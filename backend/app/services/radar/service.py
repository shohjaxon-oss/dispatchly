"""Saved Lane Radar and Tenant-History Broker Scorecard Service (Step 08.5).

All radar matches evaluate strictly against the tenant's own ingested loads (no scraping).
All broker scorecards derive strictly from the tenant's own historical invoices, messages,
and loads, reporting sample size `n`, lookback `period_days`, and `insufficient_data`
whenever `n < min_sample_size`.
"""

from __future__ import annotations

import statistics
import uuid
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain import Broker, Load, LoadRateItem, LoadStop
from app.models.ingestion import Message
from app.models.invoicing import Invoice
from app.models.radar import LaneMatch, SavedLaneSearch
from app.schemas.errors import NotFoundError
from app.schemas.radar import (
    BrokerScorecardResponse,
    SavedLaneSearchCreate,
    ScorecardMetric,
)
from app.services.analytics.lanes import LaneAnalyticsService
from app.services.notification.service import NotificationService


class RadarAndScorecardService:
    """Evaluates saved lane searches on tenant loads and computes broker scorecards."""

    def __init__(self, db: AsyncSession, organization_id: uuid.UUID) -> None:
        self.db = db
        self.org_id = organization_id

    async def create_saved_search(
        self,
        payload: SavedLaneSearchCreate,
        actor_id: uuid.UUID | None = None,
    ) -> SavedLaneSearch:
        rule = SavedLaneSearch(
            organization_id=self.org_id,
            name=payload.name,
            origin_states=[s.strip().upper() for s in payload.origin_states if s.strip()],
            dest_states=[s.strip().upper() for s in payload.dest_states if s.strip()],
            equipment_types=[e.strip().lower() for e in payload.equipment_types if e.strip()],
            min_rpm=payload.min_rpm,
            broker_ids=[str(b) for b in payload.broker_ids],
            window_days=payload.window_days,
            is_active=True,
            created_by=actor_id,
        )
        self.db.add(rule)
        await self.db.flush()
        return rule

    async def list_saved_searches(self) -> list[SavedLaneSearch]:
        stmt = (
            select(SavedLaneSearch)
            .where(
                SavedLaneSearch.organization_id == self.org_id,
                SavedLaneSearch.deleted_at.is_(None),
            )
            .order_by(SavedLaneSearch.created_at.desc())
        )
        return list((await self.db.scalars(stmt)).all())

    async def delete_saved_search(self, search_id: uuid.UUID) -> None:
        rule = await self.db.get(SavedLaneSearch, search_id)
        if not rule or rule.organization_id != self.org_id or rule.deleted_at is not None:
            raise NotFoundError(f"Saved lane search {search_id} not found")
        rule.soft_delete()
        rule.is_active = False
        await self.db.flush()

    async def list_matches(self, limit: int = 50) -> list[tuple[LaneMatch, str]]:
        stmt = (
            select(LaneMatch)
            .where(LaneMatch.organization_id == self.org_id)
            .order_by(LaneMatch.matched_at.desc())
            .limit(limit)
        )
        matches = list((await self.db.scalars(stmt)).all())
        searches = {s.id: s.name for s in await self.list_saved_searches()}
        return [(m, searches.get(m.saved_search_id, "Saved Lane")) for m in matches]

    @staticmethod
    def _evaluate_load_against_rule(
        load: Load,
        stops: list[LoadStop],
        loaded_miles: float | None,
        rule: SavedLaneSearch,
    ) -> tuple[bool, Decimal | None, list[str]]:
        """Return `(matched, rpm_computed, explanation_reasons)` deterministically."""
        reasons: list[str] = []

        ordered_stops = sorted(stops, key=lambda s: s.stop_sequence)
        origin_state = ordered_stops[0].state.upper() if ordered_stops else None
        dest_state = ordered_stops[-1].state.upper() if len(ordered_stops) >= 2 else None

        if rule.origin_states:
            if not origin_state or origin_state not in rule.origin_states:
                return False, None, []
            reasons.append(f"Origin state '{origin_state}' matches filter {rule.origin_states}")

        if rule.dest_states:
            if not dest_state or dest_state not in rule.dest_states:
                return False, None, []
            reasons.append(f"Destination state '{dest_state}' matches filter {rule.dest_states}")

        if rule.equipment_types:
            eq = (load.equipment_type or "").lower()
            if eq not in rule.equipment_types:
                return False, None, []
            reasons.append(f"Equipment '{eq}' matches {rule.equipment_types}")

        if rule.broker_ids:
            if not load.broker_id or str(load.broker_id) not in rule.broker_ids:
                return False, None, []
            reasons.append("Broker matches saved broker filter")

        rpm_val: Decimal | None = None
        if load.target_rpm is not None:
            rpm_val = Decimal(str(load.target_rpm)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        elif load.target_rate is not None and loaded_miles and loaded_miles > 0:
            rpm_val = (Decimal(str(load.target_rate)) / Decimal(str(loaded_miles))).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )

        if rule.min_rpm is not None:
            min_rpm_dec = Decimal(str(rule.min_rpm))
            if rpm_val is None or rpm_val < min_rpm_dec:
                return False, rpm_val, []
            reasons.append(f"Computed RPM ${rpm_val}/mi >= minimum ${min_rpm_dec}/mi")
        elif rpm_val is not None:
            reasons.append(f"Computed RPM ${rpm_val}/mi")

        if not reasons:
            reasons.append("Matched general active tenant load filter")

        return True, rpm_val, reasons

    async def evaluate_load_matches(
        self,
        *,
        load: Load,
        stops: list[LoadStop],
        loaded_miles: float | None = None,
        emit_notifications: bool = True,
    ) -> list[LaneMatch]:
        """Evaluate a tenant's load against all active SavedLaneSearch rules."""
        stmt = select(SavedLaneSearch).where(
            SavedLaneSearch.organization_id == self.org_id,
            SavedLaneSearch.deleted_at.is_(None),
            SavedLaneSearch.is_active.is_(True),
        )
        rules = list((await self.db.scalars(stmt)).all())
        if not rules:
            return []

        created_matches: list[LaneMatch] = []
        notif_svc = NotificationService(self.db)

        for rule in rules:
            matched, rpm_val, reasons = self._evaluate_load_against_rule(
                load, stops, loaded_miles, rule
            )
            if not matched:
                continue

            dup_stmt = select(LaneMatch).where(
                LaneMatch.organization_id == self.org_id,
                LaneMatch.saved_search_id == rule.id,
                LaneMatch.load_id == load.id,
            )
            if await self.db.scalar(dup_stmt) is not None:
                continue

            match = LaneMatch(
                organization_id=self.org_id,
                saved_search_id=rule.id,
                load_id=load.id,
                rpm_computed=rpm_val,
                explanation=reasons,
            )
            self.db.add(match)
            created_matches.append(match)

            if emit_notifications:
                await notif_svc.emit_event(
                    event_type="load_radar_match",
                    organization_id=self.org_id,
                    title=f"Radar match: {rule.name}",
                    body="; ".join(reasons),
                    resource_id=f"{rule.id}:{load.id}",
                    state="matched",
                    payload={
                        "saved_search_id": str(rule.id),
                        "load_id": str(load.id),
                        "rpm": str(rpm_val) if rpm_val is not None else None,
                    },
                )

        await self.db.flush()
        return created_matches

    async def compute_broker_scorecard(
        self,
        *,
        broker_id: uuid.UUID,
        period_days: int = 180,
        min_sample_size: int = 3,
        now: datetime | None = None,
    ) -> BrokerScorecardResponse:
        """Compute broker scorecard strictly from tenant history with explicit n and insufficient_data states."""
        broker = await self.db.get(Broker, broker_id)
        if not broker or broker.organization_id != self.org_id or broker.deleted_at is not None:
            raise NotFoundError(f"Broker {broker_id} not found")

        ref_now = now or datetime.now(UTC)
        cutoff = ref_now - timedelta(days=period_days)

        # 1. Loads with this broker in period
        load_stmt = select(Load).where(
            Load.organization_id == self.org_id,
            Load.broker_id == broker_id,
            Load.deleted_at.is_(None),
            Load.created_at >= cutoff,
        )
        loads = list((await self.db.scalars(load_stmt)).all())
        total_loads = len(loads)
        load_ids = [ld.id for ld in loads]

        # TONU rate items across these loads
        tonu_load_ids: set[uuid.UUID] = set()
        if load_ids:
            ri_stmt = select(LoadRateItem).where(
                LoadRateItem.organization_id == self.org_id,
                LoadRateItem.load_id.in_(load_ids),
                LoadRateItem.item_type == "tonu",
            )
            for ri in (await self.db.scalars(ri_stmt)).all():
                tonu_load_ids.add(ri.load_id)

        cancel_tonu_cnt = sum(
            1 for ld in loads if ld.status == "cancelled" or ld.id in tonu_load_ids
        )
        cancel_tonu_metric = (
            ScorecardMetric(
                name="cancel_tonu_share",
                value=round(100.0 * cancel_tonu_cnt / total_loads, 2),
                unit="%",
                n=total_loads,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="computed",
                explanation=f"{cancel_tonu_cnt} cancelled/TONU out of {total_loads} loads in {period_days}d",
            )
            if total_loads >= min_sample_size
            else ScorecardMetric(
                name="cancel_tonu_share",
                value=None,
                unit="%",
                n=total_loads,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="insufficient_data",
                explanation=f"Need at least {min_sample_size} loads (have {total_loads})",
            )
        )

        # 2. Days-to-pay from paid tenant Invoices
        inv_stmt = select(Invoice).where(
            Invoice.organization_id == self.org_id,
            Invoice.broker_id == broker_id,
            Invoice.status == "paid",
            Invoice.paid_at.is_not(None),
            Invoice.issued_at >= cutoff,
            Invoice.deleted_at.is_(None),
        )
        paid_invoices = list((await self.db.scalars(inv_stmt)).all())
        dtp_values: list[float] = []
        for inv in paid_invoices:
            if inv.paid_at is None:
                continue
            p_dt = inv.paid_at if inv.paid_at.tzinfo else inv.paid_at.replace(tzinfo=UTC)
            i_dt = inv.issued_at if inv.issued_at.tzinfo else inv.issued_at.replace(tzinfo=UTC)
            dtp_values.append(max(0.0, (p_dt - i_dt).total_seconds() / 86400.0))

        n_dtp = len(dtp_values)
        if n_dtp >= min_sample_size:
            avg_dtp = round(sum(dtp_values) / n_dtp, 2)
            med_dtp = round(statistics.median(dtp_values), 2)
            avg_dtp_metric = ScorecardMetric(
                name="avg_days_to_pay",
                value=avg_dtp,
                unit="days",
                n=n_dtp,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="computed",
                explanation=f"Mean payment cycle across {n_dtp} paid invoices in {period_days}d",
            )
            med_dtp_metric = ScorecardMetric(
                name="median_days_to_pay",
                value=med_dtp,
                unit="days",
                n=n_dtp,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="computed",
                explanation=f"Median payment cycle across {n_dtp} paid invoices in {period_days}d",
            )
        else:
            avg_dtp_metric = ScorecardMetric(
                name="avg_days_to_pay",
                value=None,
                unit="days",
                n=n_dtp,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="insufficient_data",
                explanation=f"Need at least {min_sample_size} paid invoices (have {n_dtp})",
            )
            med_dtp_metric = ScorecardMetric(
                name="median_days_to_pay",
                value=None,
                unit="days",
                n=n_dtp,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="insufficient_data",
                explanation=f"Need at least {min_sample_size} paid invoices (have {n_dtp})",
            )

        # 3. Response time from tenant Message history paired by thread_id
        msg_stmt = (
            select(Message)
            .where(
                Message.organization_id == self.org_id,
                Message.created_at >= cutoff,
                Message.deleted_at.is_(None),
            )
            .order_by(Message.created_at.asc())
        )
        all_msgs = list((await self.db.scalars(msg_stmt)).all())
        broker_name_low = broker.name.lower()
        response_mins: list[float] = []
        last_outbound_by_thread: dict[str, datetime] = {}

        for m in all_msgs:
            thread_key = m.thread_key or m.sender or "default"
            matches_broker = (
                (m.sender and broker_name_low in m.sender.lower())
                or (m.recipient and broker_name_low in m.recipient.lower())
                or (m.subject and broker_name_low in m.subject.lower())
                or (m.clean_text and broker_name_low in m.clean_text.lower())
                or (broker.mc_number and m.clean_text and broker.mc_number in m.clean_text)
            )
            if not matches_broker:
                continue
            ts = m.created_at
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=UTC)
            direction = str((m.extra_metadata or {}).get("direction", "inbound")).lower()
            if direction == "outbound":
                last_outbound_by_thread[thread_key] = ts
            elif direction == "inbound" and thread_key in last_outbound_by_thread:
                delta_m = (ts - last_outbound_by_thread[thread_key]).total_seconds() / 60.0
                if delta_m >= 0:
                    response_mins.append(delta_m)
                del last_outbound_by_thread[thread_key]

        n_resp = len(response_mins)
        resp_metric = (
            ScorecardMetric(
                name="avg_response_time",
                value=round(sum(response_mins) / n_resp, 1),
                unit="minutes",
                n=n_resp,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="computed",
                explanation=f"Mean broker reply latency across {n_resp} message pairs",
            )
            if n_resp >= min_sample_size
            else ScorecardMetric(
                name="avg_response_time",
                value=None,
                unit="minutes",
                n=n_resp,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="insufficient_data",
                explanation=f"Need at least {min_sample_size} outbound->inbound pairs (have {n_resp})",
            )
        )

        # 4. Rate vs tenant lane median
        lane_svc = LaneAnalyticsService(db=self.db)
        deltas: list[float] = []
        for ld in loads:
            if ld.target_rpm is None:
                continue
            stops = getattr(ld, "stops", None) or []
            ordered = sorted(stops, key=lambda s: s.stop_sequence)
            if len(ordered) < 2:
                continue
            lane_detail = await lane_svc.get_lane_detail(
                self.org_id,
                ordered[0].state.upper(),
                ordered[-1].state.upper(),
                lookback_days=period_days,
            )
            if lane_detail.median_rpm and lane_detail.median_rpm > 0:
                deltas.append(
                    (float(ld.target_rpm) - lane_detail.median_rpm) / lane_detail.median_rpm * 100.0
                )

        n_rate = len(deltas)
        rate_metric = (
            ScorecardMetric(
                name="rate_vs_lane_median",
                value=round(sum(deltas) / n_rate, 2),
                unit="%",
                n=n_rate,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="computed",
                explanation=f"Mean premium/discount vs tenant lane median across {n_rate} loads",
            )
            if n_rate >= min_sample_size
            else ScorecardMetric(
                name="rate_vs_lane_median",
                value=None,
                unit="%",
                n=n_rate,
                min_sample_size=min_sample_size,
                period_days=period_days,
                status="insufficient_data",
                explanation=f"Need at least {min_sample_size} lane-comparable loads (have {n_rate})",
            )
        )

        return BrokerScorecardResponse(
            broker_id=broker.id,
            broker_name=broker.name,
            period_days=period_days,
            min_sample_size=min_sample_size,
            total_loads_together=total_loads,
            metrics=[
                avg_dtp_metric,
                med_dtp_metric,
                resp_metric,
                cancel_tonu_metric,
                rate_metric,
            ],
            generated_at=ref_now,
        )
