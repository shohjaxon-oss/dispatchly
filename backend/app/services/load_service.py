"""Domain Service for Loads, Multi-Stop Routing, Rates, Assignments, and Transitions."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.state_machine import InvalidTransitionError, LoadStateMachine
from app.models.audit import OutboxEvent
from app.models.domain import (
    CarrierClient,
    Driver,
    EquipmentUnit,
    Load,
    LoadAssignment,
    LoadEvent,
    LoadRateItem,
    LoadStop,
)
from app.schemas.domain import (
    DashboardSummaryResponse,
    LoadAssignmentCreate,
    LoadCreate,
    LoadRateItemCreate,
    LoadStopCreate,
    LoadUpdate,
)
from app.schemas.errors import ConflictError, NotFoundError


class LoadService:
    def __init__(self, db: AsyncSession, org_id: uuid.UUID) -> None:
        self.db = db
        self.org_id = org_id

    async def list(
        self,
        *,
        status: str | None = None,
        search: str | None = None,
        carrier_id: uuid.UUID | None = None,
        broker_id: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Load], int]:
        query = (
            select(Load)
            .where(
                Load.organization_id == self.org_id,
                Load.deleted_at.is_(None),
            )
            .options(
                selectinload(Load.stops),
                selectinload(Load.rate_items),
                selectinload(Load.assignments),
                selectinload(Load.events),
            )
        )
        if status:
            query = query.where(Load.status == status)
        if carrier_id:
            query = query.where(Load.carrier_id == carrier_id)
        if broker_id:
            query = query.where(Load.broker_id == broker_id)
        if search:
            query = query.where(
                (Load.commodity.ilike(f"%{search}%")) | (Load.equipment_type.ilike(f"%{search}%"))
            )

        count_stmt = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_stmt)).scalar() or 0

        query = query.order_by(Load.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(query)
        items = list(result.scalars().all())
        return items, total

    async def get_by_id(self, load_id: uuid.UUID) -> Load:
        stmt = (
            select(Load)
            .where(
                Load.id == load_id,
                Load.organization_id == self.org_id,
                Load.deleted_at.is_(None),
            )
            .options(
                selectinload(Load.stops),
                selectinload(Load.rate_items),
                selectinload(Load.assignments),
                selectinload(Load.events),
            )
        )
        load = (await self.db.execute(stmt)).scalar_one_or_none()
        if not load:
            raise NotFoundError(f"Load {load_id} not found")
        return load

    async def create(
        self,
        data: LoadCreate,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> Load:
        # Validate stops
        if len(data.stops) < 2:
            raise ConflictError("A load must have at least 2 stops (pickup and delivery)")
        has_pickup = any(s.stop_type == "pickup" for s in data.stops)
        has_delivery = any(s.stop_type == "delivery" for s in data.stops)
        if not has_pickup or not has_delivery:
            raise ConflictError("Load stops must include at least one pickup and one delivery")

        load = Load(
            organization_id=self.org_id,
            carrier_id=data.carrier_id,
            broker_id=data.broker_id,
            status="new",
            reference_numbers=data.reference_numbers,
            equipment_type=data.equipment_type,
            weight_lbs=data.weight_lbs,
            piece_count=data.piece_count,
            commodity=data.commodity,
            temperature_f=data.temperature_f,
            target_rate=data.target_rate,
            target_rpm=data.target_rpm,
            currency=data.currency,
            notes=data.notes,
            version=1,
        )
        self.db.add(load)
        await self.db.flush()

        for s in data.stops:
            stop = LoadStop(
                organization_id=self.org_id,
                load_id=load.id,
                stop_sequence=s.stop_sequence,
                stop_type=s.stop_type,
                address_raw=s.address_raw,
                city=s.city,
                state=s.state,
                postal_code=s.postal_code,
                country=s.country,
                window_start=s.window_start,
                window_end=s.window_end,
                appointment_ref=s.appointment_ref,
            )
            self.db.add(stop)

        for r in data.rate_items:
            rate = LoadRateItem(
                organization_id=self.org_id,
                load_id=load.id,
                item_type=r.item_type,
                amount=r.amount,
                currency=r.currency,
                notes=r.notes,
            )
            self.db.add(rate)

        # Initial event
        event = LoadEvent(
            organization_id=self.org_id,
            load_id=load.id,
            event_type="status",
            actor_id=actor_id,
            actor_email=actor_email,
            text=f"Load created with status 'new' and {len(data.stops)} stops",
            payload={"status": "new", "stops_count": len(data.stops)},
            occurred_at=datetime.now(UTC),
        )
        self.db.add(event)

        # Transactional outbox event
        outbox = OutboxEvent(
            organization_id=self.org_id,
            event_type="load.created",
            aggregate_type="load",
            aggregate_id=str(load.id),
            payload={"load_id": str(load.id), "status": "new", "equipment": load.equipment_type},
        )
        self.db.add(outbox)

        await self.db.flush()
        return await self.get_by_id(load.id)

    async def update(
        self, load_id: uuid.UUID, data: LoadUpdate, if_match_version: int | None = None
    ) -> Load:
        load = await self.get_by_id(load_id)
        if if_match_version is not None and load.version != if_match_version:
            raise ConflictError(
                f"Version conflict: current version is {load.version}, expected {if_match_version}"
            )

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(load, field, value)
        load.version += 1

        await self.db.flush()
        return await self.get_by_id(load.id)

    async def add_stop(self, load_id: uuid.UUID, data: LoadStopCreate) -> LoadStop:
        load = await self.get_by_id(load_id)
        stop = LoadStop(
            organization_id=self.org_id,
            load_id=load.id,
            stop_sequence=data.stop_sequence,
            stop_type=data.stop_type,
            address_raw=data.address_raw,
            city=data.city,
            state=data.state,
            postal_code=data.postal_code,
            country=data.country,
            window_start=data.window_start,
            window_end=data.window_end,
            appointment_ref=data.appointment_ref,
        )
        self.db.add(stop)
        load.version += 1
        await self.db.flush()
        return stop

    async def add_rate_item(self, load_id: uuid.UUID, data: LoadRateItemCreate) -> LoadRateItem:
        load = await self.get_by_id(load_id)
        item = LoadRateItem(
            organization_id=self.org_id,
            load_id=load.id,
            item_type=data.item_type,
            amount=data.amount,
            currency=data.currency,
            notes=data.notes,
        )
        self.db.add(item)
        load.version += 1
        await self.db.flush()
        return item

    async def assign(
        self,
        load_id: uuid.UUID,
        data: LoadAssignmentCreate,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> LoadAssignment:
        load = await self.get_by_id(load_id)

        # Verify driver belongs to this org
        driver_stmt = select(Driver).where(
            Driver.id == data.driver_id,
            Driver.organization_id == self.org_id,
        )
        driver = (await self.db.execute(driver_stmt)).scalar_one_or_none()
        if not driver:
            raise NotFoundError(f"Driver {data.driver_id} not found in this organization")

        # Deactivate any previous active assignment for this load
        for a in load.assignments:
            if a.is_active:
                a.is_active = False

        assignment = LoadAssignment(
            organization_id=self.org_id,
            load_id=load.id,
            driver_id=data.driver_id,
            tractor_id=data.tractor_id,
            trailer_id=data.trailer_id,
            assigned_at=datetime.now(UTC),
            is_active=True,
        )
        self.db.add(assignment)

        # Record event
        event = LoadEvent(
            organization_id=self.org_id,
            load_id=load.id,
            event_type="note",
            actor_id=actor_id,
            actor_email=actor_email,
            text=f"Driver '{driver.full_name}' assigned to load",
            payload={"driver_id": str(driver.id), "driver_name": driver.full_name},
            occurred_at=datetime.now(UTC),
        )
        self.db.add(event)

        # Outbox event
        outbox = OutboxEvent(
            organization_id=self.org_id,
            event_type="load.assigned",
            aggregate_type="load",
            aggregate_id=str(load.id),
            payload={
                "load_id": str(load.id),
                "driver_id": str(driver.id),
                "driver_name": driver.full_name,
            },
        )
        self.db.add(outbox)
        load.version += 1

        await self.db.flush()
        return assignment

    async def transition(
        self,
        load_id: uuid.UUID,
        target_status: str,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
        user_role: str = "dispatcher",
        reason: str | None = None,
    ) -> Load:
        load = await self.get_by_id(load_id)

        # Calculate linehaul amount
        linehaul_amount: float = sum(
            float(item.amount) for item in load.rate_items if item.item_type == "linehaul"
        )
        has_active_assignment = any(a.is_active for a in load.assignments)

        # Check confirmed documents for invoicing guard
        has_required_documents = True
        if target_status == "invoiced":
            from app.models.document import Document
            doc_stmt = select(Document).where(
                Document.load_id == load.id,
                Document.organization_id == self.org_id,
                Document.status == "confirmed",
                Document.deleted_at.is_(None),
            )
            doc_res = await self.db.execute(doc_stmt)
            confirmed_docs = list(doc_res.scalars().all())
            confirmed_types = {d.document_type for d in confirmed_docs}
            has_required_documents = "bol" in confirmed_types and "pod" in confirmed_types

        # Find previous status from latest status event if any
        prev_status_event = next((e for e in load.events if e.event_type == "status"), None)
        prev_status: str | None = (
            str(prev_status_event.payload.get("to"))
            if prev_status_event and prev_status_event.payload
            else None
        )

        try:
            LoadStateMachine.validate_transition(
                load.status,
                target_status,
                carrier_id=load.carrier_id,
                linehaul_amount=linehaul_amount,
                has_active_assignment=has_active_assignment,
                has_required_documents=has_required_documents,
                user_role=user_role,
                reason=reason,
                previous_status=prev_status,
            )
        except InvalidTransitionError as exc:
            raise ConflictError(exc.detail) from exc

        old_status = load.status
        load.status = target_status
        load.version += 1

        # Record status change event
        event = LoadEvent(
            organization_id=self.org_id,
            load_id=load.id,
            event_type="status",
            actor_id=actor_id,
            actor_email=actor_email,
            text=f"Status changed from '{old_status}' to '{target_status}'"
            + (f" (Reason: {reason})" if reason else ""),
            payload={"from": old_status, "to": target_status, "reason": reason},
            occurred_at=datetime.now(UTC),
        )
        self.db.add(event)

        # Outbox event
        outbox = OutboxEvent(
            organization_id=self.org_id,
            event_type="load.status_changed",
            aggregate_type="load",
            aggregate_id=str(load.id),
            payload={
                "load_id": str(load.id),
                "from": old_status,
                "to": target_status,
                "reason": reason,
            },
        )
        self.db.add(outbox)

        await self.db.flush()
        return await self.get_by_id(load.id)

    async def delete(self, load_id: uuid.UUID) -> None:
        load = await self.get_by_id(load_id)
        load.soft_delete()
        await self.db.flush()

    async def get_dashboard_summary(self) -> DashboardSummaryResponse:
        # Total loads
        total_loads_stmt = select(func.count()).where(
            Load.organization_id == self.org_id,
            Load.deleted_at.is_(None),
        )
        total_loads = (await self.db.execute(total_loads_stmt)).scalar() or 0

        # Loads by status
        status_stmt = (
            select(Load.status, func.count())
            .where(
                Load.organization_id == self.org_id,
                Load.deleted_at.is_(None),
            )
            .group_by(Load.status)
        )
        status_rows = (await self.db.execute(status_stmt)).all()
        loads_by_status = {row[0]: row[1] for row in status_rows}

        # Unassigned booked loads
        active_assignment_load_ids = select(LoadAssignment.load_id).where(
            LoadAssignment.organization_id == self.org_id,
            LoadAssignment.is_active.is_(True),
        )
        unassigned_booked_stmt = select(func.count()).where(
            Load.organization_id == self.org_id,
            Load.status == "booked",
            Load.deleted_at.is_(None),
            Load.id.not_in(active_assignment_load_ids),
        )
        unassigned_booked = (await self.db.execute(unassigned_booked_stmt)).scalar() or 0

        # Carriers count
        carriers_stmt = select(func.count()).where(
            CarrierClient.organization_id == self.org_id,
            CarrierClient.deleted_at.is_(None),
        )
        total_carriers = (await self.db.execute(carriers_stmt)).scalar() or 0

        # Active drivers count
        drivers_stmt = select(func.count()).where(
            Driver.organization_id == self.org_id,
            Driver.is_active.is_(True),
        )
        active_drivers = (await self.db.execute(drivers_stmt)).scalar() or 0

        # Active equipment count
        equip_stmt = select(func.count()).where(
            EquipmentUnit.organization_id == self.org_id,
            EquipmentUnit.is_active.is_(True),
        )
        active_equipment = (await self.db.execute(equip_stmt)).scalar() or 0

        return DashboardSummaryResponse(
            total_loads=total_loads,
            loads_by_status=loads_by_status,
            unassigned_booked_loads=unassigned_booked,
            total_carriers=total_carriers,
            active_drivers=active_drivers,
            active_equipment=active_equipment,
        )
