"""Unit tests for Step 08.5: Saved Lane Radar Matching & Tenant-History Broker Scorecards."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.domain import Broker, Load, LoadRateItem, LoadStop
from app.models.ingestion import Message
from app.models.invoicing import Invoice
from app.models.radar import SavedLaneSearch
from app.services.radar.service import RadarAndScorecardService


def _make_async_db() -> AsyncMock:
    db = AsyncMock()
    db.added: list[object] = []

    def _add(obj: object) -> None:
        if getattr(obj, "id", None) is None and hasattr(obj, "id"):
            obj.id = uuid.uuid4()
        db.added.append(obj)

    db.add = MagicMock(side_effect=_add)
    db.flush = AsyncMock()
    return db


@pytest.mark.asyncio
async def test_saved_lane_matching_deterministic_with_explanation() -> None:
    """Saved lane rules match tenant loads deterministically and record explanation reasons."""
    org_id = uuid.uuid4()
    broker_id = uuid.uuid4()
    rule_match = SavedLaneSearch(
        id=uuid.uuid4(),
        organization_id=org_id,
        name="Midwest to TX Reefer >= $2.50",
        origin_states=["IL", "WI"],
        dest_states=["TX"],
        equipment_types=["reefer"],
        min_rpm=Decimal("2.50"),
        broker_ids=[],
        window_days=7,
        is_active=True,
    )
    rule_miss_rpm = SavedLaneSearch(
        id=uuid.uuid4(),
        organization_id=org_id,
        name="High RPM Filter >= $4.00",
        origin_states=["IL"],
        dest_states=["TX"],
        equipment_types=["reefer"],
        min_rpm=Decimal("4.00"),
        broker_ids=[],
        window_days=7,
        is_active=True,
    )

    load = Load(
        id=uuid.uuid4(),
        organization_id=org_id,
        broker_id=broker_id,
        equipment_type="reefer",
        target_rate=2800.0,
        target_rpm=None,
    )
    stops = [
        LoadStop(
            id=uuid.uuid4(),
            organization_id=org_id,
            load_id=load.id,
            stop_sequence=1,
            stop_type="pickup",
            address_raw="Chicago, IL",
            city="Chicago",
            state="IL",
            window_start=datetime(2026, 6, 1, 8, 0, tzinfo=UTC),
            window_end=datetime(2026, 6, 1, 12, 0, tzinfo=UTC),
        ),
        LoadStop(
            id=uuid.uuid4(),
            organization_id=org_id,
            load_id=load.id,
            stop_sequence=2,
            stop_type="delivery",
            address_raw="Dallas, TX",
            city="Dallas",
            state="TX",
            window_start=datetime(2026, 6, 2, 8, 0, tzinfo=UTC),
            window_end=datetime(2026, 6, 2, 12, 0, tzinfo=UTC),
        ),
    ]

    db = _make_async_db()
    rules_res = MagicMock()
    rules_res.all.return_value = [rule_match, rule_miss_rpm]
    db.scalars = AsyncMock(return_value=rules_res)
    db.scalar = AsyncMock(return_value=None)

    svc = RadarAndScorecardService(db=db, organization_id=org_id)
    matches = await svc.evaluate_load_matches(
        load=load,
        stops=stops,
        loaded_miles=1000.0,
        emit_notifications=False,
    )

    assert len(matches) == 1
    assert matches[0].saved_search_id == rule_match.id
    assert matches[0].rpm_computed == Decimal("2.80")
    assert any("Origin state 'IL'" in r for r in matches[0].explanation)
    assert any("Computed RPM $2.80/mi >= minimum $2.50/mi" in r for r in matches[0].explanation)


@pytest.mark.asyncio
async def test_broker_scorecard_metrics_and_insufficient_data_states() -> None:
    """Broker scorecard computes exact days-to-pay, response time, and cancel/TONU share; returns insufficient_data when n < min_sample_size."""
    org_id = uuid.uuid4()
    broker_id = uuid.uuid4()
    now = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)
    broker = Broker(id=broker_id, organization_id=org_id, name="Reliable Freight")

    # 3 loads (1 cancelled, 1 active with TONU, 1 delivered) -> cancel/TONU share = 66.67%
    l1 = Load(id=uuid.uuid4(), organization_id=org_id, broker_id=broker_id, status="cancelled", created_at=now - timedelta(days=10))
    l2 = Load(id=uuid.uuid4(), organization_id=org_id, broker_id=broker_id, status="delivered", created_at=now - timedelta(days=8))
    l3 = Load(id=uuid.uuid4(), organization_id=org_id, broker_id=broker_id, status="delivered", created_at=now - timedelta(days=5))
    tonu_item = LoadRateItem(id=uuid.uuid4(), organization_id=org_id, load_id=l2.id, item_type="tonu", amount=250.0)

    # 3 paid invoices: 10d, 20d, 30d -> avg = 20.0, median = 20.0
    inv1 = Invoice(id=uuid.uuid4(), organization_id=org_id, load_id=l1.id, carrier_id=uuid.uuid4(), broker_id=broker_id, invoice_number="1", status="paid", issued_at=now - timedelta(days=40), paid_at=now - timedelta(days=30), subtotal_usd=Decimal("100"), total_usd=Decimal("100"), amount_paid_usd=Decimal("100"))
    inv2 = Invoice(id=uuid.uuid4(), organization_id=org_id, load_id=l2.id, carrier_id=uuid.uuid4(), broker_id=broker_id, invoice_number="2", status="paid", issued_at=now - timedelta(days=30), paid_at=now - timedelta(days=10), subtotal_usd=Decimal("100"), total_usd=Decimal("100"), amount_paid_usd=Decimal("100"))
    inv3 = Invoice(id=uuid.uuid4(), organization_id=org_id, load_id=l3.id, carrier_id=uuid.uuid4(), broker_id=broker_id, invoice_number="3", status="paid", issued_at=now - timedelta(days=35), paid_at=now - timedelta(days=5), subtotal_usd=Decimal("100"), total_usd=Decimal("100"), amount_paid_usd=Decimal("100"))

    # Only 1 message pair (< min_sample_size=3) -> response time must be insufficient_data!
    m_out = Message(
        id=uuid.uuid4(),
        organization_id=org_id,
        thread_key="t1",
        content_hash="a" * 64,
        sender="disp@org.test",
        recipient="rep@reliablefreight.com",
        subject="Reliable Freight Load",
        extra_metadata={"direction": "outbound"},
        created_at=now - timedelta(hours=2),
    )
    m_in = Message(
        id=uuid.uuid4(),
        organization_id=org_id,
        thread_key="t1",
        content_hash="b" * 64,
        sender="Reliable Freight <rep@reliablefreight.com>",
        recipient="disp@org.test",
        subject="Re: Reliable Freight Load",
        extra_metadata={"direction": "inbound"},
        created_at=now - timedelta(hours=1),
    )

    db = _make_async_db()
    db.get = AsyncMock(return_value=broker)

    def _res(items: list[object]) -> MagicMock:
        m = MagicMock()
        m.all.return_value = items
        return m

    db.scalars = AsyncMock(
        side_effect=[
            _res([l1, l2, l3]),
            _res([tonu_item]),
            _res([inv1, inv2, inv3]),
            _res([m_out, m_in]),
        ]
    )

    svc = RadarAndScorecardService(db=db, organization_id=org_id)
    card = await svc.compute_broker_scorecard(
        broker_id=broker_id,
        period_days=180,
        min_sample_size=3,
        now=now,
    )

    assert card.total_loads_together == 3
    by_name = {m.name: m for m in card.metrics}

    assert by_name["avg_days_to_pay"].status == "computed"
    assert by_name["avg_days_to_pay"].value == 20.0
    assert by_name["avg_days_to_pay"].n == 3
    assert by_name["median_days_to_pay"].value == 20.0

    assert by_name["cancel_tonu_share"].status == "computed"
    assert by_name["cancel_tonu_share"].value == 66.67

    assert by_name["avg_response_time"].status == "insufficient_data"
    assert by_name["avg_response_time"].value is None
    assert by_name["avg_response_time"].n == 1

    assert by_name["rate_vs_lane_median"].status == "insufficient_data"
    assert by_name["rate_vs_lane_median"].value is None
