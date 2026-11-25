"""Unit tests for domain services (Carrier, Driver, Equipment, Broker, Load, Dashboard)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.models.domain import (
    Broker,
    Driver,
    Load,
    LoadRateItem,
    LoadStop,
)
from app.schemas.domain import (
    BrokerContactCreate,
    BrokerCreate,
    CarrierCreate,
    CarrierUpdate,
    DriverCreate,
    EquipmentCreate,
    LoadAssignmentCreate,
    LoadCreate,
    LoadStopCreate,
)
from app.schemas.errors import ConflictError, NotFoundError
from app.services.broker_service import BrokerService
from app.services.carrier_service import CarrierService
from app.services.driver_service import DriverService
from app.services.equipment_service import EquipmentService
from app.services.load_service import LoadService


@pytest.mark.asyncio
async def test_carrier_service_crud() -> None:
    org_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    svc = CarrierService(mock_db, org_id)

    # 1. Create
    create_dto = CarrierCreate(
        legal_name="Samarkand Express LLC",
        mc_number="MC-554433",
        status="active",
        payment_terms="quickpay_2_percent",
    )
    carrier = await svc.create(create_dto)
    assert carrier.legal_name == "Samarkand Express LLC"
    assert carrier.mc_number == "MC-554433"
    assert carrier.version == 1
    mock_db.add.assert_called_once_with(carrier)

    # 2. Get not found raises 404
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result
    with pytest.raises(NotFoundError):
        await svc.get_by_id(uuid.uuid4())

    # 3. Update with optimistic lock conflict raises 409
    carrier.version = 2
    mock_result.scalar_one_or_none.return_value = carrier
    with pytest.raises(ConflictError) as exc_info:
        await svc.update(
            carrier.id,
            CarrierUpdate(legal_name="New Name LLC"),
            if_match_version=1,
        )
    assert "Version conflict" in str(exc_info.value)


@pytest.mark.asyncio
async def test_driver_and_equipment_service() -> None:
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.add = MagicMock()

    driver_svc = DriverService(mock_db, org_id)
    driver = await driver_svc.create(
        DriverCreate(
            carrier_id=carrier_id,
            full_name="Temur Aliev",
            phone="+12025550199",
            language="uz",
        )
    )
    assert driver.full_name == "Temur Aliev"
    assert driver.is_active is True
    mock_db.add.assert_called_with(driver)

    equip_svc = EquipmentService(mock_db, org_id)
    tractor = await equip_svc.create(
        EquipmentCreate(
            carrier_id=carrier_id,
            unit_type="tractor",
            unit_number="TRK-900",
            equipment_type="power_only",
        )
    )
    assert tractor.unit_number == "TRK-900"
    assert tractor.is_active is True


@pytest.mark.asyncio
async def test_broker_service_with_contacts() -> None:
    org_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    svc = BrokerService(mock_db, org_id)

    broker_obj = Broker(
        organization_id=org_id,
        name="Echo Global Logistics",
        mc_number="MC-223344",
        verification_status="unknown",
        version=1,
    )
    broker_obj.contacts = []
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = broker_obj
    mock_db.execute.return_value = mock_result

    broker = await svc.create(
        BrokerCreate(
            name="Echo Global Logistics",
            mc_number="MC-223344",
            verification_status="unknown",
            contacts=[
                BrokerContactCreate(
                    full_name="Alex Mercer",
                    email="alex@echologistics.com",
                    role="broker_rep",
                )
            ],
        )
    )
    assert broker.name == "Echo Global Logistics"


@pytest.mark.asyncio
async def test_load_lifecycle_multi_stop_and_transitions() -> None:
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()
    driver_id = uuid.uuid4()
    user_id = uuid.uuid4()
    now = datetime.now(UTC)
    mock_db = AsyncMock()
    mock_db.add = MagicMock()

    load_svc = LoadService(mock_db, org_id)

    # 1. Invalid load creation (both pickup, no delivery) raises ConflictError
    with pytest.raises(ConflictError) as exc_info:
        await load_svc.create(
            LoadCreate(
                equipment_type="dry_van",
                stops=[
                    LoadStopCreate(
                        stop_sequence=1,
                        stop_type="pickup",
                        address_raw="100 Main St, Chicago, IL",
                        city="Chicago",
                        state="IL",
                        window_start=now,
                        window_end=now + timedelta(hours=2),
                    ),
                    LoadStopCreate(
                        stop_sequence=2,
                        stop_type="pickup",
                        address_raw="200 Main St, Chicago, IL",
                        city="Chicago",
                        state="IL",
                        window_start=now,
                        window_end=now + timedelta(hours=3),
                    ),
                ],
            )
        )
    assert "at least one pickup and one delivery" in str(exc_info.value)

    # 2. Valid load creation
    load_id = uuid.uuid4()
    created_load = Load(
        id=load_id,
        organization_id=org_id,
        carrier_id=carrier_id,
        status="new",
        equipment_type="dry_van",
        weight_lbs=38000.0,
        commodity="Electronics",
        currency="USD",
        version=1,
    )
    created_load.stops = [
        LoadStop(
            organization_id=org_id,
            load_id=load_id,
            stop_sequence=1,
            stop_type="pickup",
            address_raw="100 Main St, Chicago, IL",
            city="Chicago",
            state="IL",
            window_start=now,
            window_end=now + timedelta(hours=2),
        ),
        LoadStop(
            organization_id=org_id,
            load_id=load_id,
            stop_sequence=2,
            stop_type="delivery",
            address_raw="500 South St, Atlanta, GA",
            city="Atlanta",
            state="GA",
            window_start=now + timedelta(days=2),
            window_end=now + timedelta(days=2, hours=4),
        ),
    ]
    created_load.rate_items = [
        LoadRateItem(
            organization_id=org_id,
            load_id=load_id,
            item_type="linehaul",
            amount=2800.0,
            currency="USD",
        )
    ]
    created_load.assignments = []
    created_load.events = []

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = created_load
    mock_db.execute.return_value = mock_result

    # 3. Transition: new -> negotiating
    load = await load_svc.transition(
        load_id, "negotiating", actor_id=user_id, actor_email="dispatcher@test.com"
    )
    assert load.status == "negotiating"

    # 4. Transition: negotiating -> booked (has carrier & linehaul rate)
    load = await load_svc.transition(
        load_id, "booked", actor_id=user_id, actor_email="dispatcher@test.com"
    )
    assert load.status == "booked"

    # 5. Transition to picked_up without assignment fails (Guard check)
    with pytest.raises(ConflictError) as exc_info:
        await load_svc.transition(
            load_id, "picked_up", actor_id=user_id, actor_email="dispatcher@test.com"
        )
    assert "without an active driver assignment" in str(exc_info.value)

    # 6. Assign driver and verify picked_up succeeds
    driver_obj = Driver(
        id=driver_id,
        organization_id=org_id,
        carrier_id=carrier_id,
        full_name="Sherzod Karimov",
        is_active=True,
    )

    def mock_execute(stmt: object, *args: object, **kwargs: object) -> MagicMock:
        res = MagicMock()
        if "driver" in str(stmt).lower():
            res.scalar_one_or_none.return_value = driver_obj
        else:
            res.scalar_one_or_none.return_value = created_load
        return res

    mock_db.execute.side_effect = mock_execute

    assignment = await load_svc.assign(
        load_id,
        LoadAssignmentCreate(driver_id=driver_id),
        actor_id=user_id,
        actor_email="dispatcher@test.com",
    )
    assert assignment.is_active is True
    created_load.assignments.append(assignment)

    load = await load_svc.transition(
        load_id, "picked_up", actor_id=user_id, actor_email="dispatcher@test.com"
    )
    assert load.status == "picked_up"
