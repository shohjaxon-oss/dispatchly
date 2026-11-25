"""Domain Service for Equipment Units (Tractors / Trailers)."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain import EquipmentUnit
from app.schemas.domain import EquipmentCreate, EquipmentUpdate
from app.schemas.errors import NotFoundError


class EquipmentService:
    def __init__(self, db: AsyncSession, org_id: uuid.UUID) -> None:
        self.db = db
        self.org_id = org_id

    async def list(
        self,
        *,
        carrier_id: uuid.UUID | None = None,
        unit_type: str | None = None,
        is_active: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[EquipmentUnit], int]:
        query = select(EquipmentUnit).where(EquipmentUnit.organization_id == self.org_id)
        if carrier_id:
            query = query.where(EquipmentUnit.carrier_id == carrier_id)
        if unit_type:
            query = query.where(EquipmentUnit.unit_type == unit_type)
        if is_active is not None:
            query = query.where(EquipmentUnit.is_active == is_active)

        count_stmt = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_stmt)).scalar() or 0

        query = query.order_by(EquipmentUnit.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(query)
        items = list(result.scalars().all())
        return items, total

    async def get_by_id(self, unit_id: uuid.UUID) -> EquipmentUnit:
        stmt = select(EquipmentUnit).where(
            EquipmentUnit.id == unit_id,
            EquipmentUnit.organization_id == self.org_id,
        )
        unit = (await self.db.execute(stmt)).scalar_one_or_none()
        if not unit:
            raise NotFoundError(f"Equipment unit {unit_id} not found")
        return unit

    async def create(self, data: EquipmentCreate) -> EquipmentUnit:
        unit = EquipmentUnit(
            organization_id=self.org_id,
            carrier_id=data.carrier_id,
            unit_type=data.unit_type,
            unit_number=data.unit_number,
            equipment_type=data.equipment_type,
            max_weight_lbs=data.max_weight_lbs,
            length_ft=data.length_ft,
            is_active=data.is_active,
        )
        self.db.add(unit)
        await self.db.flush()
        return unit

    async def update(self, unit_id: uuid.UUID, data: EquipmentUpdate) -> EquipmentUnit:
        unit = await self.get_by_id(unit_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(unit, field, value)
        await self.db.flush()
        return unit

    async def delete(self, unit_id: uuid.UUID) -> None:
        unit = await self.get_by_id(unit_id)
        unit.is_active = False
        await self.db.flush()
