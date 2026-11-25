"""Transactional Outbox Service — guarantees at-least-once asynchronous event delivery."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import OutboxEvent

MAX_DELIVERY_ATTEMPTS = 5


class OutboxService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def record_event(
        self,
        *,
        aggregate_type: str,
        aggregate_id: str,
        event_type: str,
        payload: dict[str, Any],
        organization_id: uuid.UUID | None = None,
    ) -> OutboxEvent:
        """Record an outbox event in the same DB transaction as domain mutations."""
        event = OutboxEvent(
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_type=event_type,
            payload=payload,
            organization_id=organization_id,
            attempts=0,
            is_dead_letter=False,
        )
        self.db.add(event)
        await self.db.flush()
        return event

    async def fetch_pending_events(self, limit: int = 50) -> list[OutboxEvent]:
        """Fetch uncompleted outbox events ready for background processing."""
        stmt = (
            select(OutboxEvent)
            .where(
                OutboxEvent.processed_at.is_(None),
                OutboxEvent.is_dead_letter.is_(False),
            )
            .order_by(OutboxEvent.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        result = await self.db.scalars(stmt)
        return list(result.all())

    async def mark_processed(self, event_id: uuid.UUID) -> None:
        """Mark event as successfully dispatched."""
        event = await self.db.get(OutboxEvent, event_id)
        if event:
            event.processed_at = datetime.now(UTC).isoformat()
            await self.db.commit()

    async def record_failure(self, event_id: uuid.UUID, error_msg: str) -> None:
        """Record a dispatch failure; escalate to Dead Letter Queue if max attempts exceeded."""
        event = await self.db.get(OutboxEvent, event_id)
        if not event:
            return

        event.attempts += 1
        event.last_error = error_msg
        if event.attempts >= MAX_DELIVERY_ATTEMPTS:
            event.is_dead_letter = True

        await self.db.commit()
