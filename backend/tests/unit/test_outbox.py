"""Unit tests for Transactional Outbox pattern and Dead Letter Queue."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock

import pytest
from app.models.audit import OutboxEvent
from app.services.outbox_service import MAX_DELIVERY_ATTEMPTS, OutboxService


@pytest.mark.asyncio
async def test_record_event() -> None:
    mock_db = AsyncMock()
    service = OutboxService(mock_db)

    event = await service.record_event(
        aggregate_type="Load",
        aggregate_id="load-456",
        event_type="LoadBooked",
        payload={"rate": 3200, "broker": "TQL"},
    )
    assert event.aggregate_type == "Load"
    assert event.aggregate_id == "load-456"
    assert event.attempts == 0
    assert event.is_dead_letter is False
    assert event.processed_at is None
    mock_db.add.assert_called_once_with(event)


@pytest.mark.asyncio
async def test_mark_processed() -> None:
    event_id = uuid.uuid4()
    event = OutboxEvent(
        id=event_id,
        aggregate_type="Load",
        aggregate_id="load-1",
        event_type="Booked",
        payload={},
        attempts=0,
        is_dead_letter=False,
    )

    mock_db = AsyncMock()
    mock_db.get.return_value = event

    service = OutboxService(mock_db)
    await service.mark_processed(event_id)

    assert event.processed_at is not None
    assert event.is_dead_letter is False
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_failure_retry_and_dead_letter_escalation() -> None:
    """After MAX_DELIVERY_ATTEMPTS failures, event must be escalated to Dead Letter Queue."""
    event_id = uuid.uuid4()
    event = OutboxEvent(
        id=event_id,
        aggregate_type="Load",
        aggregate_id="load-1",
        event_type="Booked",
        payload={},
        attempts=MAX_DELIVERY_ATTEMPTS - 1,  # 4 attempts already
        is_dead_letter=False,
    )

    mock_db = AsyncMock()
    mock_db.get.return_value = event

    service = OutboxService(mock_db)
    await service.record_failure(event_id, "Connection timeout to webhook")

    assert event.attempts == MAX_DELIVERY_ATTEMPTS
    assert event.last_error == "Connection timeout to webhook"
    assert event.is_dead_letter is True  # Escalated!
    mock_db.commit.assert_called_once()
