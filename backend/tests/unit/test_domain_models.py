"""Unit tests for Step 03 domain models and schema constraints."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from app.models.domain import (
    LOAD_EVENT_TYPES,
    LOAD_STATUSES,
    RATE_ITEM_TYPES,
    Broker,
    BrokerContact,
    CarrierClient,
    Driver,
    EquipmentUnit,
    Load,
    LoadAssignment,
    LoadEvent,
    LoadRateItem,
    LoadStop,
)


def test_carrier_client_model() -> None:
    org_id = uuid.uuid4()
    carrier = CarrierClient(
        organization_id=org_id,
        legal_name="Samarkand Freightway LLC",
        mc_number="MC-123456",
        dot_number="DOT-789012",
        status="active",
        payment_terms="quickpay_2_percent",
        version=1,
    )
    assert carrier.organization_id == org_id
    assert carrier.legal_name == "Samarkand Freightway LLC"
    assert carrier.mc_number == "MC-123456"
    assert carrier.status == "active"
    assert carrier.version == 1
    assert carrier.deleted_at is None


def test_driver_model() -> None:
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()
    driver = Driver(
        organization_id=org_id,
        carrier_id=carrier_id,
        full_name="Bobur Mirzo",
        phone="+1234567890",
        language="uz",
        telegram_link_state="unlinked",
        is_active=True,
    )
    assert driver.carrier_id == carrier_id
    assert driver.language == "uz"
    assert driver.telegram_link_state == "unlinked"
    assert driver.is_active is True


def test_equipment_unit_model() -> None:
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()
    tractor = EquipmentUnit(
        organization_id=org_id,
        carrier_id=carrier_id,
        unit_type="tractor",
        unit_number="TRK-101",
        equipment_type="power_only",
        is_active=True,
    )
    trailer = EquipmentUnit(
        organization_id=org_id,
        carrier_id=carrier_id,
        unit_type="trailer",
        unit_number="TRL-501",
        equipment_type="reefer",
        max_weight_lbs=44000.0,
        length_ft=53.0,
        is_active=True,
    )
    assert tractor.unit_type == "tractor"
    assert trailer.unit_type == "trailer"
    assert trailer.equipment_type == "reefer"
    assert trailer.max_weight_lbs == 44000.0


def test_broker_and_contact_models() -> None:
    org_id = uuid.uuid4()
    broker = Broker(
        organization_id=org_id,
        name="C.H. Robinson Worldwide",
        mc_number="MC-140000",
        verification_status="unknown",  # Truth-first default
    )
    assert broker.name == "C.H. Robinson Worldwide"
    assert broker.verification_status == "unknown"

    contact = BrokerContact(
        organization_id=org_id,
        broker_id=broker.id,
        full_name="Sarah Connor",
        email="sarah.connor@chrobinson.com",
        role="senior_rep",
    )
    assert contact.full_name == "Sarah Connor"
    assert contact.role == "senior_rep"


def test_load_model_with_multi_stop_and_rate_items() -> None:
    org_id = uuid.uuid4()
    load_id = uuid.uuid4()
    now = datetime.now(UTC)

    load = Load(
        id=load_id,
        organization_id=org_id,
        status="new",
        equipment_type="dry_van",
        weight_lbs=42500.0,
        commodity="Automotive Parts",
        reference_numbers=["PO-998877", "BOL-112233"],
        currency="USD",
        target_rate=3200.0,
    )
    assert load.status in LOAD_STATUSES
    assert load.status == "new"
    assert "PO-998877" in load.reference_numbers

    # Stop 1: Pickup in Detroit, MI
    pickup = LoadStop(
        organization_id=org_id,
        load_id=load_id,
        stop_sequence=1,
        stop_type="pickup",
        address_raw="1000 Ford Way, Detroit, MI 48201",
        city="Detroit",
        state="MI",
        postal_code="48201",
        window_start=now,
        window_end=now + timedelta(hours=3),
    )
    # Stop 2: Delivery in Dallas, TX
    delivery = LoadStop(
        organization_id=org_id,
        load_id=load_id,
        stop_sequence=2,
        stop_type="delivery",
        address_raw="2000 Logistics Blvd, Dallas, TX 75201",
        city="Dallas",
        state="TX",
        postal_code="75201",
        window_start=now + timedelta(days=2),
        window_end=now + timedelta(days=2, hours=4),
    )

    assert pickup.stop_type == "pickup"
    assert delivery.stop_type == "delivery"
    assert delivery.stop_sequence > pickup.stop_sequence

    # Rate item
    linehaul = LoadRateItem(
        organization_id=org_id,
        load_id=load_id,
        item_type="linehaul",
        amount=3000.0,
        currency="USD",
    )
    fuel = LoadRateItem(
        organization_id=org_id,
        load_id=load_id,
        item_type="fuel_surcharge",
        amount=200.0,
        currency="USD",
    )
    assert linehaul.item_type in RATE_ITEM_TYPES
    assert fuel.item_type in RATE_ITEM_TYPES
    assert linehaul.amount + fuel.amount == 3200.0


def test_load_assignment_and_event() -> None:
    org_id = uuid.uuid4()
    load_id = uuid.uuid4()
    driver_id = uuid.uuid4()

    assignment = LoadAssignment(
        organization_id=org_id,
        load_id=load_id,
        driver_id=driver_id,
        assigned_at=datetime.now(UTC),
        is_active=True,
    )
    assert assignment.is_active is True

    event = LoadEvent(
        organization_id=org_id,
        load_id=load_id,
        event_type="status",
        text="Status changed from negotiating to booked",
        payload={"from": "negotiating", "to": "booked"},
        occurred_at=datetime.now(UTC),
    )
    assert event.event_type in LOAD_EVENT_TYPES
    assert event.payload["to"] == "booked"
