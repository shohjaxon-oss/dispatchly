"""Domain Service for Carrier Clients."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain import CarrierClient
from app.schemas.domain import CarrierCreate, CarrierUpdate
from app.schemas.errors import ConflictError, NotFoundError


class CarrierService:
    def __init__(self, db: AsyncSession, org_id: uuid.UUID) -> None:
        self.db = db
        self.org_id = org_id

    async def list(
        self,
        *,
        status: str | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[CarrierClient], int]:
        query = select(CarrierClient).where(
            CarrierClient.organization_id == self.org_id,
            CarrierClient.deleted_at.is_(None),
        )
        if status:
            query = query.where(CarrierClient.status == status)
        if search:
            query = query.where(
                (CarrierClient.legal_name.ilike(f"%{search}%"))
                | (CarrierClient.mc_number.ilike(f"%{search}%"))
                | (CarrierClient.dot_number.ilike(f"%{search}%"))
            )

        count_stmt = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_stmt)).scalar() or 0

        query = query.order_by(CarrierClient.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(query)
        items = list(result.scalars().all())
        return items, total

    async def get_by_id(self, carrier_id: uuid.UUID) -> CarrierClient:
        stmt = select(CarrierClient).where(
            CarrierClient.id == carrier_id,
            CarrierClient.organization_id == self.org_id,
            CarrierClient.deleted_at.is_(None),
        )
        carrier = (await self.db.execute(stmt)).scalar_one_or_none()
        if not carrier:
            raise NotFoundError(f"Carrier {carrier_id} not found")
        return carrier

    async def create(self, data: CarrierCreate) -> CarrierClient:
        carrier = CarrierClient(
            organization_id=self.org_id,
            legal_name=data.legal_name,
            mc_number=data.mc_number,
            dot_number=data.dot_number,
            contact_email=data.contact_email,
            contact_phone=data.contact_phone,
            payment_terms=data.payment_terms,
            factoring_company=data.factoring_company,
            status=data.status,
            version=1,
        )
        self.db.add(carrier)
        await self.db.flush()
        return carrier

    async def update(
        self, carrier_id: uuid.UUID, data: CarrierUpdate, if_match_version: int | None = None
    ) -> CarrierClient:
        carrier = await self.get_by_id(carrier_id)
        if if_match_version is not None and carrier.version != if_match_version:
            msg = (
                f"Version conflict: current version is {carrier.version}, "
                f"expected {if_match_version}"
            )
            raise ConflictError(msg)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(carrier, field, value)
        carrier.version += 1

        await self.db.flush()
        return carrier

    async def delete(self, carrier_id: uuid.UUID) -> None:
        carrier = await self.get_by_id(carrier_id)
        carrier.soft_delete()
        await self.db.flush()
