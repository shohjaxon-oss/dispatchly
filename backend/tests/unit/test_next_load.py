"""Unit tests for Step 08.6: Next-Load Deadhead Assistant, Ranking, Tie-Breaking, Missing Positions, and HOS Note."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.domain import Load, LoadStop
from app.schemas.next_load import NextLoadRecommendRequest
from app.services.fuel.service import DieselPriceRecord, FuelPriceService
from app.services.next_load.service import NextLoadAssistantService


def _make_load_with_stops(
    *,
    org_id: uuid.UUID,
    load_id: uuid.UUID,
    origin_city: str,
    origin_state: str,
    dest_city: str,
    dest_state: str,
    rate: float,
    pickup_start: datetime,
    pickup_end: datetime,
) -> Load:
    ld = Load(
        id=load_id,
        organization_id=org_id,
        status="new",
        equipment_type="dry_van",
        target_rate=rate,
        reference_numbers=[f"REF-{str(load_id)[:6]}"],
    )
    ld.stops = [
        LoadStop(
            id=uuid.uuid4(),
            organization_id=org_id,
            load_id=load_id,
            stop_sequence=1,
            stop_type="pickup",
            address_raw=f"{origin_city}, {origin_state}",
            city=origin_city,
            state=origin_state,
            window_start=pickup_start,
            window_end=pickup_end,
        ),
        LoadStop(
            id=uuid.uuid4(),
            organization_id=org_id,
            load_id=load_id,
            stop_sequence=2,
            stop_type="delivery",
            address_raw=f"{dest_city}, {dest_state}",
            city=dest_city,
            state=dest_state,
            window_start=pickup_start + timedelta(days=1),
            window_end=pickup_end + timedelta(days=1),
        ),
    ]
    return ld


@pytest.mark.asyncio
async def test_next_load_ranking_deadhead_windows_and_hos_disclaimer() -> None:
    """Next-load assistant ranks by net profit, enforces deadhead/window bounds, and states HOS not evaluated."""
    org_id = uuid.uuid4()
    now = datetime(2026, 6, 1, 8, 0, tzinfo=UTC)

    # Driver in Indianapolis, IN
    # Candidate A: Chicago, IL -> Atlanta, GA ($2,600) — closer deadhead (~180 mi)
    # Candidate B: Los Angeles, CA -> Seattle, WA ($3,500) — deadhead > 250 mi -> filtered out!
    # Candidate C: Outside 48h window -> filtered out!
    id_a = uuid.UUID("00000000-0000-0000-0000-000000000001")
    id_b = uuid.UUID("00000000-0000-0000-0000-000000000002")
    id_c = uuid.UUID("00000000-0000-0000-0000-000000000003")

    load_a = _make_load_with_stops(
        org_id=org_id,
        load_id=id_a,
        origin_city="Chicago",
        origin_state="IL",
        dest_city="Atlanta",
        dest_state="GA",
        rate=2600.0,
        pickup_start=now + timedelta(hours=6),
        pickup_end=now + timedelta(hours=10),
    )
    load_b = _make_load_with_stops(
        org_id=org_id,
        load_id=id_b,
        origin_city="Los Angeles",
        origin_state="CA",
        dest_city="Seattle",
        dest_state="WA",
        rate=3500.0,
        pickup_start=now + timedelta(hours=6),
        pickup_end=now + timedelta(hours=10),
    )
    load_c = _make_load_with_stops(
        org_id=org_id,
        load_id=id_c,
        origin_city="Columbus",
        origin_state="OH",
        dest_city="Memphis",
        dest_state="TN",
        rate=1900.0,
        pickup_start=now + timedelta(hours=72),  # outside 48h window
        pickup_end=now + timedelta(hours=80),
    )

    db = AsyncMock()
    loads_res = MagicMock()
    loads_res.all.return_value = [load_a, load_b, load_c]
    assigned_res = MagicMock()
    assigned_res.all.return_value = []
    db.scalars = AsyncMock(side_effect=[loads_res, assigned_res])

    fuel_mock = MagicMock(spec=FuelPriceService)
    fuel_mock.get_current_fuel_price.return_value = DieselPriceRecord(
        price_per_gallon=4.00,
        effective_date="2026-06-01",
        region="US",
        source="us_eia_open_data",
        captured_at=now,
        is_stale=False,
    )

    svc = NextLoadAssistantService(db=db, organization_id=org_id, fuel_svc=fuel_mock)
    resp = await svc.recommend(
        NextLoadRecommendRequest(
            available_from_city="Indianapolis",
            available_from_state="IN",
            available_at=now,
            max_deadhead_miles=250,
            window_hours=48,
            driver_available_hours_manual=9.5,
        )
    )

    assert resp.hos_evaluated is False
    assert "HOS not evaluated" in resp.hos_disclaimer
    assert resp.driver_available_hours_manual == 9.5
    assert len(resp.recommendations) == 1
    rec = resp.recommendations[0]
    assert rec.load_id == id_a
    assert rec.deadhead_miles is not None and rec.deadhead_miles <= 250
    assert rec.estimated_net_profit_usd is not None
    assert rec.confidence == "high"
    assert rec.action_draft_only is True


@pytest.mark.asyncio
async def test_next_load_tie_breaking_and_missing_driver_position_low_confidence() -> None:
    """Missing driver position produces low confidence and explicit assumption; tie-breaking is deterministic."""
    org_id = uuid.uuid4()
    now = datetime(2026, 6, 1, 8, 0, tzinfo=UTC)

    id_1 = uuid.UUID("00000000-0000-0000-0000-000000000010")
    id_2 = uuid.UUID("00000000-0000-0000-0000-000000000020")

    load_1 = _make_load_with_stops(
        org_id=org_id,
        load_id=id_1,
        origin_city="Chicago",
        origin_state="IL",
        dest_city="Dallas",
        dest_state="TX",
        rate=2500.0,
        pickup_start=now + timedelta(hours=4),
        pickup_end=now + timedelta(hours=8),
    )
    load_2 = _make_load_with_stops(
        org_id=org_id,
        load_id=id_2,
        origin_city="Chicago",
        origin_state="IL",
        dest_city="Dallas",
        dest_state="TX",
        rate=2500.0,
        pickup_start=now + timedelta(hours=4),
        pickup_end=now + timedelta(hours=8),
    )

    db = AsyncMock()
    loads_res = MagicMock()
    loads_res.all.return_value = [load_2, load_1]  # reversed order
    assigned_res = MagicMock()
    assigned_res.all.return_value = []
    db.scalars = AsyncMock(side_effect=[loads_res, assigned_res])

    fuel_mock = MagicMock(spec=FuelPriceService)
    fuel_mock.get_current_fuel_price.return_value = DieselPriceRecord(
        price_per_gallon=3.90,
        effective_date="2026-06-01",
        region="US",
        source="us_eia_open_data",
        captured_at=now,
        is_stale=False,
    )

    svc = NextLoadAssistantService(db=db, organization_id=org_id, fuel_svc=fuel_mock)
    resp = await svc.recommend(NextLoadRecommendRequest(available_at=now))

    assert resp.driver_position_source == "missing"
    assert len(resp.recommendations) == 2
    assert [r.load_id for r in resp.recommendations] == [id_1, id_2]  # deterministic tie-break
    for rec in resp.recommendations:
        assert rec.confidence == "low"
        assert "driver_position" in rec.missing_inputs
        assert any("Missing driver position" in a for a in rec.assumptions)
