"""Domain Service for Drivers."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain import Driver
from app.schemas.domain import DriverCreate, DriverUpdate
from app.schemas.errors import NotFoundError


class DriverService:
    def __init__(self, db: AsyncSession, org_id: uuid.UUID) -> None:
        self.db = db
        self.org_id = org_id

    async def list(
        self,
        *,
        carrier_id: uuid.UUID | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Driver], int]:
        query = select(Driver).where(Driver.organization_id == self.org_id)
        if carrier_id:
            query = query.where(Driver.carrier_id == carrier_id)
        if is_active is not None:
            query = query.where(Driver.is_active == is_active)
        if search:
            query = query.where(
                (Driver.full_name.ilike(f"%{search}%")) | (Driver.phone.ilike(f"%{search}%"))
            )

        count_stmt = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_stmt)).scalar() or 0

        query = query.order_by(Driver.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(query)
        items = list(result.scalars().all())
        return items, total

    async def get_by_id(self, driver_id: uuid.UUID) -> Driver:
        stmt = select(Driver).where(
            Driver.id == driver_id,
            Driver.organization_id == self.org_id,
        )
        driver = (await self.db.execute(stmt)).scalar_one_or_none()
        if not driver:
            raise NotFoundError(f"Driver {driver_id} not found")
        return driver

    async def create(self, data: DriverCreate) -> Driver:
        driver = Driver(
            organization_id=self.org_id,
            carrier_id=data.carrier_id,
            full_name=data.full_name,
            phone=data.phone,
            language=data.language,
            license_number=data.license_number,
            license_expires_at=data.license_expires_at,
            telegram_chat_id=data.telegram_chat_id,
            telegram_link_state=data.telegram_link_state,
            is_active=data.is_active,
        )
        self.db.add(driver)
        await self.db.flush()
        return driver

    async def update(self, driver_id: uuid.UUID, data: DriverUpdate) -> Driver:
        driver = await self.get_by_id(driver_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(driver, field, value)
        await self.db.flush()
        return driver

    async def delete(self, driver_id: uuid.UUID) -> None:
        driver = await self.get_by_id(driver_id)
        driver.is_active = False
        await self.db.flush()
