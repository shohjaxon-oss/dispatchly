"""Unit tests for Driver Bot Flows, Location Tracking & ETA (Step 07)."""

from __future__ import annotations

import datetime
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.models.domain import Driver, Load, LoadAssignment, LoadEvent, LoadStop
from app.models.telegram import DriverChannel
from app.services.telegram.eta import DriverETAService
from app.services.telegram.service import GEOFENCE_RADIUS_MILES, TelegramDriverService


@pytest.fixture
def org_id():
    return uuid.uuid4()


@pytest.fixture
def driver_id():
    return uuid.uuid4()


@pytest.fixture
def load_id():
    return uuid.uuid4()


@pytest.mark.asyncio
async def test_driver_action_button_creates_load_event(org_id, driver_id, load_id):
    """Pressing action buttons (arrived_pickup, loaded, etc.) records LoadEvent with kind=driver."""
    channel = MagicMock(spec=DriverChannel)
    channel.organization_id = org_id
    channel.driver_id = driver_id
    channel.status = "active"

    load = MagicMock(spec=Load)
    load.id = load_id
    load.organization_id = org_id

    db = AsyncMock()
    # Mock finding channel
    exec_chan_mock = MagicMock()
    exec_chan_mock.scalar_one_or_none.return_value = channel
    # Mock finding active load
    exec_load_mock = MagicMock()
    exec_load_mock.scalar_one_or_none.return_value = load

    db.execute.side_effect = [exec_chan_mock, exec_load_mock]

    svc = TelegramDriverService(db=db)
    res = await svc.handle_driver_action(telegram_user_id=987654321, action="arrived_pickup")

    assert res["action"] == "arrived_pickup"
    assert res["load_id"] == str(load_id)
    assert "Driver arrived at pickup" in res["event_text"]

    # Verify LoadEvent was added
    added_event = [call.args[0] for call in db.add.call_args_list if isinstance(call.args[0], LoadEvent)]
    assert len(added_event) == 1
    assert added_event[0].event_type == "note"
    assert added_event[0].actor_email == f"driver:{driver_id}"


@pytest.mark.asyncio
async def test_geofence_arrival_detection_suggested_event(org_id, driver_id, load_id):
    """When driver pings within 0.5 miles of a stop, a SUGGESTED geofence arrival event is emitted."""
    channel = MagicMock(spec=DriverChannel)
    channel.organization_id = org_id
    channel.driver_id = driver_id
    channel.status = "active"

    # Chicago stop at coordinates (41.8781, -87.6298)
    stop = MagicMock(spec=LoadStop)
    stop.city = "Chicago"
    stop.state = "IL"
    stop.stop_type = "pickup"

    load = MagicMock(spec=Load)
    load.id = load_id
    load.organization_id = org_id
    load.stops = [stop]

    db = AsyncMock()
    exec_chan_mock = MagicMock()
    exec_chan_mock.scalar_one_or_none.return_value = channel
    exec_load_mock = MagicMock()
    exec_load_mock.scalar_one_or_none.return_value = load
    db.execute.side_effect = [exec_chan_mock, exec_load_mock]

    svc = TelegramDriverService(db=db)

    # Driver is at (41.8790, -87.6300) which is ~0.06 miles from stop (< 0.5 mi)
    res = await svc.handle_location_ping(
        telegram_user_id=987654321,
        latitude=41.8790,
        longitude=-87.6300,
        accuracy_m=10.0,
    )

    assert res["recorded"] is True
    assert res["geofence_event"] is not None
    assert "SUGGESTED" in res["geofence_event"]
    assert "pickup" in res["geofence_event"]


@pytest.mark.asyncio
async def test_geofence_outside_threshold_no_event(org_id, driver_id, load_id):
    """When driver is 50 miles away from stop, no geofence event is emitted."""
    channel = MagicMock(spec=DriverChannel)
    channel.organization_id = org_id
    channel.driver_id = driver_id
    channel.status = "active"

    stop = MagicMock(spec=LoadStop)
    stop.city = "Chicago"
    stop.state = "IL"
    stop.stop_type = "pickup"

    load = MagicMock(spec=Load)
    load.id = load_id
    load.organization_id = org_id
    load.stops = [stop]

    db = AsyncMock()
    exec_chan_mock = MagicMock()
    exec_chan_mock.scalar_one_or_none.return_value = channel
    exec_load_mock = MagicMock()
    exec_load_mock.scalar_one_or_none.return_value = load
    db.execute.side_effect = [exec_chan_mock, exec_load_mock]

    svc = TelegramDriverService(db=db)

    # Driver is in Rockford, IL (~75 miles away)
    res = await svc.handle_location_ping(
        telegram_user_id=987654321,
        latitude=42.2711,
        longitude=-89.0940,
    )

    assert res["recorded"] is True
    assert res["geofence_event"] is None


def test_eta_service_valid_coordinates():
    """Calculates road distance and realistic arrival time using 50mph commercial baseline."""
    eta_svc = DriverETAService()
    now = datetime.datetime(2026, 11, 27, 12, 0, 0, tzinfo=datetime.timezone.utc)

    # Chicago (41.8781, -87.6298) to Indianapolis (39.7684, -86.1581)
    # Great circle ~165 miles * 1.22 circuity = ~201 miles
    # At 50 mph = ~4 hours (241 minutes)
    res = eta_svc.calculate_eta(
        driver_lat=41.8781,
        driver_lon=-87.6298,
        dest_lat=39.7684,
        dest_lon=-86.1581,
        current_time=now,
        driver_delay_minutes=30,
    )

    assert res.status == "available"
    assert res.remaining_miles is not None
    assert 190 <= res.remaining_miles <= 215
    assert res.estimated_transit_minutes is not None
    assert res.estimated_transit_minutes > 240
    assert res.estimated_arrival_utc is not None
    assert res.estimated_arrival_utc > now + datetime.timedelta(hours=4)


def test_eta_service_missing_coordinates():
    """When driver or stop coordinates cannot be resolved, status is strictly unavailable."""
    eta_svc = DriverETAService()

    # Missing driver location
    res_no_driver = eta_svc.calculate_eta(
        driver_lat=None,
        driver_lon=None,
        dest_lat=39.7684,
        dest_lon=-86.1581,
    )
    assert res_no_driver.status == "unavailable"
    assert res_no_driver.estimated_arrival_utc is None
    assert "Driver GPS coordinates unavailable" in (res_no_driver.reason or "")

    # Missing destination coordinates
    res_no_dest = eta_svc.calculate_eta(
        driver_lat=41.8781,
        driver_lon=-87.6298,
        dest_lat=None,
        dest_lon=None,
    )
    assert res_no_dest.status == "unavailable"
    assert "Destination stop coordinates unresolved" in (res_no_dest.reason or "")
