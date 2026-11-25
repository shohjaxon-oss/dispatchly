"""Pydantic schemas for Step 03 Domain Models (Carrier, Driver, Equipment, Broker, Load)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

# ── Carrier Schemas ────────────────────────────────────────────────────────────


class CarrierBase(BaseModel):
    legal_name: str = Field(..., min_length=2, max_length=255)
    mc_number: str | None = Field(None, max_length=20)
    dot_number: str | None = Field(None, max_length=20)
    contact_email: str | None = Field(None, max_length=255)
    contact_phone: str | None = Field(None, max_length=30)
    payment_terms: str = Field("quickpay_2_percent", max_length=50)
    factoring_company: str | None = Field(None, max_length=255)
    status: str = Field("active", max_length=30)


class CarrierCreate(CarrierBase):
    pass


class CarrierUpdate(BaseModel):
    legal_name: str | None = Field(None, min_length=2, max_length=255)
    mc_number: str | None = None
    dot_number: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    payment_terms: str | None = None
    factoring_company: str | None = None
    status: str | None = None


class CarrierResponse(CarrierBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    version: int


class CarrierListResponse(BaseModel):
    items: list[CarrierResponse]
    total: int
    next_cursor: str | None = None


# ── Driver Schemas ─────────────────────────────────────────────────────────────


class DriverBase(BaseModel):
    carrier_id: uuid.UUID
    full_name: str = Field(..., min_length=2, max_length=255)
    phone: str | None = Field(None, max_length=30)
    language: str = Field("uz", max_length=10)
    license_number: str | None = Field(None, max_length=50)
    license_expires_at: datetime | None = None
    telegram_chat_id: str | None = Field(None, max_length=50)
    telegram_link_state: str = Field("unlinked", max_length=30)
    is_active: bool = True


class DriverCreate(DriverBase):
    pass


class DriverUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    language: str | None = None
    license_number: str | None = None
    license_expires_at: datetime | None = None
    telegram_chat_id: str | None = None
    telegram_link_state: str | None = None
    is_active: bool | None = None


class DriverResponse(DriverBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class DriverListResponse(BaseModel):
    items: list[DriverResponse]
    total: int
    next_cursor: str | None = None


# ── Equipment Schemas ──────────────────────────────────────────────────────────


class EquipmentBase(BaseModel):
    carrier_id: uuid.UUID
    unit_type: str = Field(..., max_length=20)  # tractor, trailer
    unit_number: str = Field(..., min_length=1, max_length=50)
    equipment_type: str = Field("dry_van", max_length=50)
    vin: str | None = Field(None, max_length=50)
    max_weight_lbs: float | None = None
    length_ft: float | None = None
    is_active: bool = True


class EquipmentCreate(EquipmentBase):
    pass


class EquipmentUpdate(BaseModel):
    unit_type: str | None = None
    unit_number: str | None = None
    equipment_type: str | None = None
    vin: str | None = None
    max_weight_lbs: float | None = None
    length_ft: float | None = None
    is_active: bool | None = None


class EquipmentResponse(EquipmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class EquipmentListResponse(BaseModel):
    items: list[EquipmentResponse]
    total: int
    next_cursor: str | None = None


# ── Broker Schemas ─────────────────────────────────────────────────────────────


class BrokerContactCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    email: str | None = Field(None, max_length=255)
    phone: str | None = Field(None, max_length=30)
    extension: str | None = Field(None, max_length=20)
    role: str = Field("rep", max_length=50)


class BrokerContactResponse(BrokerContactCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    broker_id: uuid.UUID
    created_at: datetime


class BrokerBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    mc_number: str | None = Field(None, max_length=20)
    dot_number: str | None = Field(None, max_length=20)
    primary_email: str | None = Field(None, max_length=255)
    primary_phone: str | None = Field(None, max_length=30)
    credit_score: int | None = Field(None, ge=0, le=100)
    verification_status: str = Field("unknown", max_length=30)
    dnu_reason: str | None = None
    notes: str | None = None


class BrokerCreate(BrokerBase):
    contacts: list[BrokerContactCreate] = Field(default_factory=list)


class BrokerUpdate(BaseModel):
    name: str | None = None
    mc_number: str | None = None
    dot_number: str | None = None
    primary_email: str | None = None
    primary_phone: str | None = None
    credit_score: int | None = None
    verification_status: str | None = None
    dnu_reason: str | None = None
    notes: str | None = None


class BrokerResponse(BrokerBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    contacts: list[BrokerContactResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    version: int


class BrokerListResponse(BaseModel):
    items: list[BrokerResponse]
    total: int
    next_cursor: str | None = None


# ── Load Child Schemas (Stop, Rate, Assignment, Event) ─────────────────────────


class LoadStopCreate(BaseModel):
    stop_sequence: int = Field(..., ge=1)
    stop_type: str = Field(..., pattern="^(pickup|delivery)$")
    address_raw: str = Field(..., min_length=2, max_length=500)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=2, max_length=10)
    postal_code: str | None = Field(None, max_length=20)
    country: str = Field("USA", max_length=10)
    window_start: datetime
    window_end: datetime
    appointment_ref: str | None = Field(None, max_length=100)


class LoadStopResponse(LoadStopCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    load_id: uuid.UUID
    organization_id: uuid.UUID
    created_at: datetime


class LoadRateItemCreate(BaseModel):
    item_type: str = Field(
        ...,
        pattern="^(linehaul|fuel_surcharge|detention|lumper|tonu|other)$",
    )
    amount: float = Field(..., ge=0)
    currency: str = Field("USD", min_length=3, max_length=3)
    notes: str | None = Field(None, max_length=255)


class LoadRateItemResponse(LoadRateItemCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    load_id: uuid.UUID
    organization_id: uuid.UUID
    created_at: datetime


class LoadAssignmentCreate(BaseModel):
    driver_id: uuid.UUID
    tractor_id: uuid.UUID | None = None
    trailer_id: uuid.UUID | None = None


class LoadAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    load_id: uuid.UUID
    driver_id: uuid.UUID
    tractor_id: uuid.UUID | None = None
    trailer_id: uuid.UUID | None = None
    assigned_at: datetime
    is_active: bool


class LoadEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    load_id: uuid.UUID
    event_type: str
    actor_id: uuid.UUID | None = None
    actor_email: str | None = None
    text: str
    payload: dict[str, Any] = Field(default_factory=dict)
    occurred_at: datetime


# ── Load Schemas ───────────────────────────────────────────────────────────────


class LoadCreate(BaseModel):
    carrier_id: uuid.UUID | None = None
    broker_id: uuid.UUID | None = None
    reference_numbers: list[str] = Field(default_factory=list)
    equipment_type: str = Field("dry_van", max_length=50)
    weight_lbs: float | None = None
    piece_count: int | None = None
    commodity: str | None = Field(None, max_length=255)
    temperature_f: float | None = None
    target_rate: float | None = None
    target_rpm: float | None = None
    currency: str = Field("USD", min_length=3, max_length=3)
    notes: str | None = None
    stops: list[LoadStopCreate] = Field(..., min_length=2)
    rate_items: list[LoadRateItemCreate] = Field(default_factory=list)


class LoadUpdate(BaseModel):
    carrier_id: uuid.UUID | None = None
    broker_id: uuid.UUID | None = None
    reference_numbers: list[str] | None = None
    equipment_type: str | None = None
    weight_lbs: float | None = None
    piece_count: int | None = None
    commodity: str | None = None
    temperature_f: float | None = None
    target_rate: float | None = None
    target_rpm: float | None = None
    notes: str | None = None


class LoadTransitionRequest(BaseModel):
    target_status: str
    reason: str | None = Field(None, max_length=500)


class LoadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    carrier_id: uuid.UUID | None = None
    broker_id: uuid.UUID | None = None
    status: str
    previous_status: str | None = None
    reference_numbers: list[str] = Field(default_factory=list)
    equipment_type: str
    weight_lbs: float | None = None
    piece_count: int | None = None
    commodity: str | None = None
    temperature_f: float | None = None
    target_rate: float | None = None
    target_rpm: float | None = None
    currency: str
    notes: str | None = None
    created_at: datetime
    updated_at: datetime
    version: int

    stops: list[LoadStopResponse] = Field(default_factory=list)
    rate_items: list[LoadRateItemResponse] = Field(default_factory=list)
    assignments: list[LoadAssignmentResponse] = Field(default_factory=list)
    events: list[LoadEventResponse] = Field(default_factory=list)


class LoadListResponse(BaseModel):
    items: list[LoadResponse]
    total: int
    next_cursor: str | None = None


# ── Dashboard Summary ──────────────────────────────────────────────────────────


class DashboardSummaryResponse(BaseModel):
    total_loads: int
    loads_by_status: dict[str, int]
    unassigned_booked_loads: int
    total_carriers: int
    active_drivers: int
    active_equipment: int
