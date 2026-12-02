"""Next-Load Deadhead Assistant Service (Step 08.6).

Ranks tenant's own unassigned open loads by estimated net profit using Step 06
ProfitCalculatorService and Step 06/07 routing/ETA data.
Explicitly DOES NOT evaluate FMCSA Hours of Service (HOS) compliance.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain import Broker, Driver, Load, LoadAssignment, LoadEvent, LoadStop
from app.models.telegram import DriverLocationPing
from app.schemas.errors import NotFoundError
from app.schemas.next_load import (
    CandidateLoadRecommendation,
    DraftNextLoadRequest,
    DraftNextLoadResponse,
    NextLoadRecommendRequest,
    NextLoadRecommendResponse,
)
from app.services.audit_service import AuditService
from app.services.calculator.service import ProfitCalculatorService
from app.services.fuel.service import FuelPriceService
from app.services.routing.service import (
    HIGHWAY_CIRCUITY_FACTOR,
    RoutingService,
    haversine_miles,
)

AVERAGE_TRUCK_SPEED_MPH = 52.0


class NextLoadAssistantService:
    """Recommends next unassigned loads for an available driver/unit without evaluating HOS."""

    def __init__(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        routing: RoutingService | None = None,
        calculator: ProfitCalculatorService | None = None,
        fuel_svc: FuelPriceService | None = None,
    ) -> None:
        self.db = db
        self.org_id = organization_id
        self.routing = routing or RoutingService()
        self.calculator = calculator or ProfitCalculatorService()
        self.fuel_svc = fuel_svc or FuelPriceService()
        self.audit = AuditService(db)

    async def _resolve_driver_origin(
        self, req: NextLoadRecommendRequest
    ) -> tuple[
        tuple[float, float] | None,
        str | None,
        str | None,
        Literal[
            "driver_ping_gps",
            "active_delivery_stop",
            "manual_dispatcher_input",
            "missing",
        ],
        datetime,
    ]:
        available_at = req.available_at or datetime.now(UTC)

        # Manual input override if supplied
        if req.available_from_lat is not None and req.available_from_lon is not None:
            return (
                (req.available_from_lat, req.available_from_lon),
                req.available_from_city,
                req.available_from_state,
                "manual_dispatcher_input",
                available_at,
            )
        if req.available_from_city and req.available_from_state:
            coords = self.routing.resolve_city_coords(
                req.available_from_city, req.available_from_state
            )
            return (
                coords,
                req.available_from_city,
                req.available_from_state,
                "manual_dispatcher_input",
                available_at,
            )

        if req.driver_id is not None:
            driver = await self.db.get(Driver, req.driver_id)
            if not driver or driver.organization_id != self.org_id or driver.deleted_at is not None:
                raise NotFoundError(f"Driver {req.driver_id} not found")

            ping_stmt = (
                select(DriverLocationPing)
                .where(
                    DriverLocationPing.organization_id == self.org_id,
                    DriverLocationPing.driver_id == req.driver_id,
                )
                .order_by(DriverLocationPing.recorded_at.desc())
                .limit(1)
            )
            ping = await self.db.scalar(ping_stmt)
            if ping and ping.latitude is not None and ping.longitude is not None:
                return (
                    (float(ping.latitude), float(ping.longitude)),
                    None,
                    None,
                    "driver_ping_gps",
                    available_at,
                )

            # Fallback to active load delivery stop location
            assign_stmt = (
                select(LoadAssignment)
                .where(
                    LoadAssignment.organization_id == self.org_id,
                    LoadAssignment.driver_id == req.driver_id,
                    LoadAssignment.is_active.is_(True),
                )
                .order_by(LoadAssignment.assigned_at.desc())
                .limit(1)
            )
            assign = await self.db.scalar(assign_stmt)
            if assign:
                stop_stmt = (
                    select(LoadStop)
                    .where(
                        LoadStop.organization_id == self.org_id,
                        LoadStop.load_id == assign.load_id,
                    )
                    .order_by(LoadStop.stop_sequence.desc())
                    .limit(1)
                )
                last_stop = await self.db.scalar(stop_stmt)
                if last_stop:
                    coords = self.routing.resolve_city_coords(last_stop.city, last_stop.state)
                    eta_at = req.available_at or last_stop.window_end
                    return (
                        coords,
                        last_stop.city,
                        last_stop.state,
                        "active_delivery_stop",
                        eta_at,
                    )

        return None, None, None, "missing", available_at

    async def recommend(self, req: NextLoadRecommendRequest) -> NextLoadRecommendResponse:
        """Return reproducibly ranked candidate loads from tenant's unassigned pool."""
        (
            driver_coords,
            driver_city,
            driver_state,
            pos_source,
            available_at,
        ) = await self._resolve_driver_origin(req)

        # Resolve diesel price cleanly (explicit input or EIA weekly diesel snapshot)
        diesel_price = req.diesel_price_per_gal
        fuel_source = "dispatcher_input"
        if diesel_price is None:
            eia = self.fuel_svc.get_current_fuel_price()
            if eia.price_per_gallon is not None:
                diesel_price = eia.price_per_gallon
                fuel_source = eia.source
            else:
                fuel_source = "unavailable"

        # Query tenant's open unassigned loads
        load_stmt = select(Load).where(
            Load.organization_id == self.org_id,
            Load.deleted_at.is_(None),
            Load.status.in_(("new", "negotiating")),
        )
        loads = list((await self.db.scalars(load_stmt)).all())

        # Exclude any load with an active assignment
        assigned_stmt = select(LoadAssignment.load_id).where(
            LoadAssignment.organization_id == self.org_id,
            LoadAssignment.is_active.is_(True),
        )
        assigned_ids = set((await self.db.scalars(assigned_stmt)).all())

        window_cutoff = available_at + timedelta(hours=req.window_hours)
        candidates: list[CandidateLoadRecommendation] = []

        for ld in loads:
            if ld.id in assigned_ids:
                continue

            stops = list(getattr(ld, "stops", None) or [])
            if not stops:
                s_stmt = (
                    select(LoadStop)
                    .where(LoadStop.organization_id == self.org_id, LoadStop.load_id == ld.id)
                    .order_by(LoadStop.stop_sequence.asc())
                )
                stops = list((await self.db.scalars(s_stmt)).all())
            else:
                stops = sorted(stops, key=lambda s: s.stop_sequence)

            if not stops:
                continue

            pickup = stops[0]
            delivery = stops[-1]
            p_start = (
                pickup.window_start
                if pickup.window_start.tzinfo
                else pickup.window_start.replace(tzinfo=UTC)
            )
            p_end = (
                pickup.window_end
                if pickup.window_end.tzinfo
                else pickup.window_end.replace(tzinfo=UTC)
            )

            if p_start > window_cutoff:
                continue

            origin_label = f"{pickup.city}, {pickup.state}"
            dest_label = f"{delivery.city}, {delivery.state}"

            assumptions: list[str] = ["HOS compliance NOT evaluated"]
            missing_inputs: list[str] = []

            # Compute loaded & deadhead miles
            route = self.routing.calculate_route(
                origin_city=pickup.city,
                origin_state=pickup.state,
                dest_city=delivery.city,
                dest_state=delivery.state,
                driver_city=driver_city,
                driver_state=driver_state,
            )
            loaded_miles = route.loaded_miles

            deadhead_miles: int | None = None
            pickup_coords = self.routing.resolve_city_coords(pickup.city, pickup.state)
            if pos_source == "missing" or driver_coords is None:
                missing_inputs.append("driver_position")
                assumptions.append("Missing driver position; deadhead miles not computable")
            elif pickup_coords is None:
                missing_inputs.append("pickup_coordinates")
                assumptions.append(f"Pickup city coordinates unavailable for {origin_label}")
            else:
                dh_gc = haversine_miles(driver_coords, pickup_coords)
                deadhead_miles = int(round(dh_gc * HIGHWAY_CIRCUITY_FACTOR))
                assumptions.append(
                    f"Deadhead {deadhead_miles} mi via {pos_source} ({HIGHWAY_CIRCUITY_FACTOR}x road circuity)"
                )

            # Filter out candidates exceeding max_deadhead_miles when deadhead is known
            if deadhead_miles is not None and deadhead_miles > req.max_deadhead_miles:
                continue

            if loaded_miles is None:
                missing_inputs.append("loaded_miles")
                assumptions.append("Loaded distance unresolvable from stop cities")
            else:
                assumptions.append(f"Loaded {loaded_miles} mi ({route.source})")

            gross_rate = float(ld.target_rate) if ld.target_rate is not None else None
            if gross_rate is None:
                missing_inputs.append("gross_rate_usd")
                assumptions.append("Target gross rate missing")

            if diesel_price is None:
                missing_inputs.append("diesel_price_per_gal")
                assumptions.append("Diesel price unavailable; fuel cost excluded")
            else:
                assumptions.append(f"Diesel ${diesel_price:.2f}/gal ({fuel_source})")

            profit_res = self.calculator.calculate(
                gross_rate_usd=gross_rate,
                loaded_miles=loaded_miles,
                deadhead_miles=deadhead_miles or 0,
                diesel_price_per_gal=diesel_price,
                fuel_source=fuel_source,
                routing_source=route.source,
            )

            # Appointment feasibility based strictly on routing duration
            appt_feasible: bool | None = None
            if deadhead_miles is not None:
                transit_hours = deadhead_miles / AVERAGE_TRUCK_SPEED_MPH
                est_arrival = available_at + timedelta(hours=transit_hours)
                appt_feasible = est_arrival <= p_end
                assumptions.append(
                    f"ETA to pickup {est_arrival.strftime('%m/%d %H:%M UTC')} @ {AVERAGE_TRUCK_SPEED_MPH:.0f} mph"
                )
            else:
                missing_inputs.append("appointment_feasibility")

            broker_name: str | None = None
            broker_verif = "unknown"
            if ld.broker_id:
                broker = await self.db.get(Broker, ld.broker_id)
                if broker and broker.organization_id == self.org_id:
                    broker_name = broker.name
                    broker_verif = broker.verification_status

            # Confidence label driven strictly by missing inputs
            if not missing_inputs:
                confidence: Literal["high", "medium", "low"] = "high"
            elif (
                "driver_position" in missing_inputs
                or "loaded_miles" in missing_inputs
                or "gross_rate_usd" in missing_inputs
            ):
                confidence = "low"
            else:
                confidence = "medium"

            candidates.append(
                CandidateLoadRecommendation(
                    load_id=ld.id,
                    reference_numbers=ld.reference_numbers or [],
                    origin=origin_label,
                    destination=dest_label,
                    equipment_type=ld.equipment_type,
                    pickup_window_start=p_start,
                    pickup_window_end=p_end,
                    deadhead_miles=deadhead_miles,
                    loaded_miles=loaded_miles,
                    gross_rate_usd=gross_rate,
                    estimated_net_profit_usd=profit_res.net_profit,
                    net_rpm=profit_res.net_rpm,
                    appointment_feasible=appt_feasible,
                    broker_name=broker_name,
                    broker_verification_status=broker_verif,
                    confidence=confidence,
                    assumptions=assumptions,
                    missing_inputs=missing_inputs,
                    action_draft_only=True,
                )
            )

        # Deterministic, reproducible ranking:
        # 1) Has computable net profit (True before False)
        # 2) Estimated net profit descending
        # 3) Deadhead miles ascending (unknown last)
        # 4) Load UUID string ascending tie-breaker
        candidates.sort(
            key=lambda c: (
                0 if c.estimated_net_profit_usd is not None else 1,
                -(c.estimated_net_profit_usd if c.estimated_net_profit_usd is not None else 0.0),
                c.deadhead_miles if c.deadhead_miles is not None else 999999,
                str(c.load_id),
            )
        )

        return NextLoadRecommendResponse(
            hos_evaluated=False,
            driver_available_hours_manual=req.driver_available_hours_manual,
            driver_position_source=pos_source,
            available_from_at=available_at,
            recommendations=candidates,
        )

    async def create_draft_assignment(
        self,
        *,
        req: DraftNextLoadRequest,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> DraftNextLoadResponse:
        """Create a dispatcher-reviewed draft assignment note/event without dispatching automatically."""
        load = await self.db.get(Load, req.load_id)
        if not load or load.organization_id != self.org_id or load.deleted_at is not None:
            raise NotFoundError(f"Load {req.load_id} not found")

        driver = await self.db.get(Driver, req.driver_id)
        if not driver or driver.organization_id != self.org_id or driver.deleted_at is not None:
            raise NotFoundError(f"Driver {req.driver_id} not found")

        ev = LoadEvent(
            organization_id=self.org_id,
            load_id=load.id,
            event_type="note",
            actor_id=actor_id,
            actor_email=actor_email,
            text=(
                f"DRAFT next-load suggestion for driver {driver.full_name} "
                f"(dispatcher confirmation required; HOS not evaluated). "
                f"{req.notes or ''}"
            ).strip(),
            payload={
                "draft_type": "next_load_assignment",
                "driver_id": str(driver.id),
                "hos_evaluated": False,
                "dispatcher_confirmed": req.dispatcher_confirmed,
            },
        )
        self.db.add(ev)
        await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action="next_load.draft_created",
            resource_type="load",
            resource_id=str(load.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "driver_id": str(driver.id),
                "hos_evaluated": False,
                "dispatcher_confirmed": req.dispatcher_confirmed,
            },
        )
        return DraftNextLoadResponse(
            status="draft_created",
            load_id=load.id,
            driver_id=driver.id,
        )
