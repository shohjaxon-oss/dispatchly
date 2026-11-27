"""Unit tests for Tenant Historical Lane & Rate Analytics (Step 06)."""

from __future__ import annotations

import datetime
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.models.domain import Load, LoadRateItem, LoadStop
from app.services.analytics.lanes import LaneAnalyticsService


def _create_mock_load(
    org_id: uuid.UUID,
    origin_city: str,
    origin_state: str,
    dest_city: str,
    dest_state: str,
    rate_amount: float,
    status: str = "delivered",
    broker_id: uuid.UUID | None = None,
) -> Load:
    load = MagicMock(spec=Load)
    load.id = uuid.uuid4()
    load.organization_id = org_id
    load.status = status
    load.broker_id = broker_id or uuid.uuid4()
    load.created_at = datetime.datetime.now(datetime.timezone.utc)
    load.deleted_at = None

    stop1 = MagicMock(spec=LoadStop)
    stop1.stop_sequence = 1
    stop1.stop_type = "pickup"
    stop1.city = origin_city
    stop1.state = origin_state

    stop2 = MagicMock(spec=LoadStop)
    stop2.stop_sequence = 2
    stop2.stop_type = "delivery"
    stop2.city = dest_city
    stop2.state = dest_state

    load.stops = [stop1, stop2]

    item = MagicMock(spec=LoadRateItem)
    item.amount = rate_amount
    item.item_type = "linehaul"
    load.rate_items = [item]
    load.target_rate = None
    return load


@pytest.fixture
def org_id():
    return uuid.uuid4()


@pytest.mark.asyncio
async def test_lane_analytics_insufficient_data_threshold(org_id):
    # Only 2 loads on IL -> TX (threshold is 3)
    load1 = _create_mock_load(org_id, "Chicago", "IL", "Dallas", "TX", 2400.0)
    load2 = _create_mock_load(org_id, "Chicago", "IL", "Houston", "TX", 2600.0)

    db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [load1, load2]
    db.execute.return_value = mock_result

    svc = LaneAnalyticsService(db)
    detail = await svc.get_lane_detail(org_id, "IL", "TX")

    assert detail.sample_size == 2
    assert detail.insufficient_data is True
    assert detail.median_rate is None
    assert detail.avg_rpm is None
    assert detail.source == "tenant_history"
    assert "Insufficient historical data" in detail.note


@pytest.mark.asyncio
async def test_lane_analytics_sufficient_data_distribution(org_id):
    # 4 loads on IL -> GA: 2000, 2200, 2400, 2600
    load1 = _create_mock_load(org_id, "Chicago", "IL", "Atlanta", "GA", 2000.0)
    load2 = _create_mock_load(org_id, "Chicago", "IL", "Atlanta", "GA", 2200.0)
    load3 = _create_mock_load(org_id, "Chicago", "IL", "Savannah", "GA", 2400.0)
    load4 = _create_mock_load(org_id, "Chicago", "IL", "Atlanta", "GA", 2600.0)

    db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [load1, load2, load3, load4]
    db.execute.return_value = mock_result

    svc = LaneAnalyticsService(db)
    detail = await svc.get_lane_detail(org_id, "IL", "GA")

    assert detail.sample_size == 4
    assert detail.insufficient_data is False
    assert detail.min_rate == 2000.0
    assert detail.max_rate == 2600.0
    assert detail.median_rate == 2300.0
    assert detail.p25_rate == 2050.0
    assert detail.p75_rate == 2550.0
    assert detail.source == "tenant_history"
    assert detail.avg_rpm is not None
    assert detail.avg_rpm > 0


@pytest.mark.asyncio
async def test_broker_rate_analytics(org_id):
    broker_id = uuid.uuid4()
    load1 = _create_mock_load(org_id, "Chicago", "IL", "Atlanta", "GA", 2200.0, broker_id=broker_id)
    load2 = _create_mock_load(org_id, "Dallas", "TX", "Chicago", "IL", 2800.0, broker_id=broker_id)
    load3 = _create_mock_load(org_id, "Memphis", "TN", "Dallas", "TX", 1500.0, broker_id=broker_id)

    db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [load1, load2, load3]
    db.execute.return_value = mock_result

    svc = LaneAnalyticsService(db)
    summary = await svc.get_broker_rates(org_id, broker_id)

    assert summary.broker_id == broker_id
    assert summary.sample_size == 3
    assert summary.insufficient_data is False
    assert summary.min_rate == 1500.0
    assert summary.max_rate == 2800.0
    assert summary.avg_rate == round((2200 + 2800 + 1500) / 3, 2)
    assert summary.source == "tenant_history"
