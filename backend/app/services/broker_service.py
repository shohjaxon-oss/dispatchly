"""Domain Service for Brokers and Broker Contacts."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.domain import Broker, BrokerContact
from app.schemas.domain import BrokerContactCreate, BrokerCreate, BrokerUpdate
from app.schemas.errors import ConflictError, NotFoundError


class BrokerService:
    def __init__(self, db: AsyncSession, org_id: uuid.UUID) -> None:
        self.db = db
        self.org_id = org_id

    async def list(
        self,
        *,
        search: str | None = None,
        verification_status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Broker], int]:
        query = (
            select(Broker)
            .where(Broker.organization_id == self.org_id)
            .options(selectinload(Broker.contacts))
        )
        if verification_status is not None:
            query = query.where(Broker.verification_status == verification_status)
        if search:
            query = query.where(
                (Broker.name.ilike(f"%{search}%"))
                | (Broker.mc_number.ilike(f"%{search}%"))
                | (Broker.dot_number.ilike(f"%{search}%"))
            )

        count_stmt = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_stmt)).scalar() or 0

        query = query.order_by(Broker.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(query)
        items = list(result.scalars().all())
        return items, total

    async def get_by_id(self, broker_id: uuid.UUID) -> Broker:
        stmt = (
            select(Broker)
            .where(
                Broker.id == broker_id,
                Broker.organization_id == self.org_id,
            )
            .options(selectinload(Broker.contacts))
        )
        broker = (await self.db.execute(stmt)).scalar_one_or_none()
        if not broker:
            raise NotFoundError(f"Broker {broker_id} not found")
        return broker

    async def create(self, data: BrokerCreate) -> Broker:
        broker = Broker(
            organization_id=self.org_id,
            name=data.name,
            mc_number=data.mc_number,
            dot_number=data.dot_number,
            verification_status=data.verification_status,
            credit_score=data.credit_score,
            dnu_reason=data.dnu_reason,
            version=1,
        )
        self.db.add(broker)
        await self.db.flush()

        for c in data.contacts:
            contact = BrokerContact(
                organization_id=self.org_id,
                broker_id=broker.id,
                full_name=c.full_name,
                email=c.email,
                phone=c.phone,
                role=c.role,
            )
            self.db.add(contact)
        await self.db.flush()
        return await self.get_by_id(broker.id)

    async def update(
        self, broker_id: uuid.UUID, data: BrokerUpdate, if_match_version: int | None = None
    ) -> Broker:
        broker = await self.get_by_id(broker_id)
        if if_match_version is not None and broker.version != if_match_version:
            msg = (
                f"Version conflict: current version is {broker.version}, "
                f"expected {if_match_version}"
            )
            raise ConflictError(msg)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(broker, field, value)
        broker.version += 1

        await self.db.flush()
        return await self.get_by_id(broker.id)

    async def add_contact(self, broker_id: uuid.UUID, data: BrokerContactCreate) -> BrokerContact:
        await self.get_by_id(broker_id)
        contact = BrokerContact(
            organization_id=self.org_id,
            broker_id=broker_id,
            full_name=data.full_name,
            email=data.email,
            phone=data.phone,
            role=data.role,
        )
        self.db.add(contact)
        await self.db.flush()
        return contact
