"""Domain ORM models for Carrier, Driver, Equipment, Broker, Load, Stops, Rates, Assignments."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin, VersionMixin

# ── 1. Carrier Client ─────────────────────────────────────────────────────────


class CarrierClient(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin, VersionMixin):
    """A motor carrier client managed by this dispatch organization."""

    __tablename__ = "carrier_client"
    __table_args__ = (
        Index("ix_carrier_org_status", "organization_id", "status"),
        Index("ix_carrier_org_mc", "organization_id", "mc_number"),
    )

    legal_name: Mapped[str] = mapped_column(String(255), nullable=False)
    mc_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    dot_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    payment_terms: Mapped[str] = mapped_column(
        String(50), default="quickpay_2_percent", nullable=False
    )
    factoring_company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(
        String(30),
        default="active",
        nullable=False,
    )

    drivers: Mapped[list[Driver]] = relationship("Driver", back_populates="carrier")
    equipment_units: Mapped[list[EquipmentUnit]] = relationship(
        "EquipmentUnit", back_populates="carrier"
    )


# ── 2. Driver ─────────────────────────────────────────────────────────────────


class Driver(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin, VersionMixin):
    """A truck driver working for a carrier client."""

    __tablename__ = "driver"
    __table_args__ = (
        Index("ix_driver_org_carrier", "organization_id", "carrier_id"),
        Index("ix_driver_org_telegram", "organization_id", "telegram_chat_id"),
    )

    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrier_client.id", ondelete="RESTRICT"),
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="uz", nullable=False)  # uz, ru, en
    license_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    license_expires_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    telegram_link_state: Mapped[str] = mapped_column(
        String(30),
        default="unlinked",
        nullable=False,
    )  # unlinked, pending, linked
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    carrier: Mapped[CarrierClient] = relationship("CarrierClient", back_populates="drivers")


# ── 3. Equipment Unit ─────────────────────────────────────────────────────────


class EquipmentUnit(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin, VersionMixin):
    """A power unit (tractor) or trailing equipment unit (trailer)."""

    __tablename__ = "equipment_unit"
    __table_args__ = (
        Index("ix_equipment_org_carrier", "organization_id", "carrier_id"),
        Index("ix_equipment_org_type", "organization_id", "unit_type", "equipment_type"),
    )

    carrier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrier_client.id", ondelete="RESTRICT"),
        nullable=False,
    )
    unit_type: Mapped[str] = mapped_column(String(20), nullable=False)  # tractor, trailer
    unit_number: Mapped[str] = mapped_column(String(50), nullable=False)
    equipment_type: Mapped[str] = mapped_column(
        String(50),
        default="dry_van",
        nullable=False,
    )  # dry_van, reefer, flatbed, step_deck, box_truck, power_only
    max_weight_lbs: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    length_ft: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    carrier: Mapped[CarrierClient] = relationship("CarrierClient", back_populates="equipment_units")


# ── 4. Broker ─────────────────────────────────────────────────────────────────


class Broker(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin, VersionMixin):
    """A freight broker issuing loads."""

    __tablename__ = "broker"
    __table_args__ = (
        Index("ix_broker_org_name", "organization_id", "name"),
        Index("ix_broker_org_mc", "organization_id", "mc_number"),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    mc_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    dot_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(30),
        default="unknown",
        nullable=False,
    )  # unknown, verified, warning, dnu
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    credit_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dnu_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    contacts: Mapped[list[BrokerContact]] = relationship("BrokerContact", back_populates="broker")
    loads: Mapped[list[Load]] = relationship("Load", back_populates="broker")


class BrokerContact(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """A contact person at a freight brokerage."""

    __tablename__ = "broker_contact"
    __table_args__ = (Index("ix_broker_contact_org_broker", "organization_id", "broker_id"),)

    broker_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("broker.id", ondelete="CASCADE"),
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    role: Mapped[str] = mapped_column(String(50), default="rep", nullable=False)

    broker: Mapped[Broker] = relationship("Broker", back_populates="contacts")


# ── 5. Load ───────────────────────────────────────────────────────────────────

LOAD_STATUSES = (
    "new",
    "negotiating",
    "booked",
    "picked_up",
    "in_transit",
    "delivered",
    "invoiced",
    "paid",
    "problem",
    "cancelled",
)


class Load(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin, VersionMixin):
    """A freight load and its lifecycle."""

    __tablename__ = "load"
    __table_args__ = (
        CheckConstraint(
            f"status IN {tuple(LOAD_STATUSES)}",
            name="ck_load_valid_status",
        ),
        Index("ix_load_org_status_updated", "organization_id", "status", "updated_at"),
        Index("ix_load_org_carrier", "organization_id", "carrier_id"),
        Index("ix_load_org_broker", "organization_id", "broker_id"),
    )

    carrier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrier_client.id", ondelete="SET NULL"),
        nullable=True,
    )
    broker_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("broker.id", ondelete="SET NULL"),
        nullable=True,
    )
    reference_numbers: Mapped[list[str]] = mapped_column(
        JSONB,
        default=list,
        server_default="[]",
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        default="new",
        server_default="new",
        nullable=False,
    )
    equipment_type: Mapped[str] = mapped_column(
        String(50),
        default="dry_van",
        server_default="dry_van",
        nullable=False,
    )
    weight_lbs: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    piece_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    commodity: Mapped[str | None] = mapped_column(String(255), nullable=True)
    temperature_f: Mapped[float | None] = mapped_column(Numeric(5, 1), nullable=True)
    target_rate: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    target_rpm: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    currency: Mapped[str] = mapped_column(
        String(3), default="USD", server_default="USD", nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    broker: Mapped[Broker | None] = relationship("Broker", back_populates="loads")
    stops: Mapped[list[LoadStop]] = relationship(
        "LoadStop",
        back_populates="load",
        order_by="LoadStop.stop_sequence",
        cascade="all, delete-orphan",
    )
    rate_items: Mapped[list[LoadRateItem]] = relationship(
        "LoadRateItem",
        back_populates="load",
        cascade="all, delete-orphan",
    )
    assignments: Mapped[list[LoadAssignment]] = relationship(
        "LoadAssignment",
        back_populates="load",
        cascade="all, delete-orphan",
    )
    events: Mapped[list[LoadEvent]] = relationship(
        "LoadEvent",
        back_populates="load",
        order_by="LoadEvent.occurred_at.desc()",
        cascade="all, delete-orphan",
    )


# ── 6. Load Stops ─────────────────────────────────────────────────────────────


class LoadStop(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """A pickup or delivery stop on a load's routing."""

    __tablename__ = "load_stop"
    __table_args__ = (
        CheckConstraint("window_end >= window_start", name="ck_load_stop_valid_window"),
        CheckConstraint("stop_type IN ('pickup', 'delivery')", name="ck_load_stop_type"),
        Index("ix_load_stop_org_load", "organization_id", "load_id", "stop_sequence", unique=True),
    )

    load_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load.id", ondelete="CASCADE"),
        nullable=False,
    )
    stop_sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    stop_type: Mapped[str] = mapped_column(String(20), nullable=False)  # pickup, delivery
    address_raw: Mapped[str] = mapped_column(String(500), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(10), nullable=False)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    country: Mapped[str] = mapped_column(
        String(10), default="USA", server_default="USA", nullable=False
    )
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    window_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    appointment_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)

    load: Mapped[Load] = relationship("Load", back_populates="stops")


# ── 7. Load Rate Items ────────────────────────────────────────────────────────

RATE_ITEM_TYPES = ("linehaul", "fuel_surcharge", "detention", "lumper", "tonu", "other")


class LoadRateItem(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """An individual line-item component of a load's total rate."""

    __tablename__ = "load_rate_item"
    __table_args__ = (
        CheckConstraint(
            f"item_type IN {RATE_ITEM_TYPES}",
            name="ck_rate_item_valid_type",
        ),
        CheckConstraint("amount >= 0", name="ck_rate_item_non_negative"),
        Index("ix_rate_item_org_load", "organization_id", "load_id"),
    )

    load_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load.id", ondelete="CASCADE"),
        nullable=False,
    )
    item_type: Mapped[str] = mapped_column(String(30), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3), default="USD", server_default="USD", nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    load: Mapped[Load] = relationship("Load", back_populates="rate_items")


# ── 8. Load Assignment ────────────────────────────────────────────────────────


class LoadAssignment(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Driver and tractor/trailer equipment assigned to move a load."""

    __tablename__ = "load_assignment"
    __table_args__ = (
        Index(
            "uq_load_single_active_assignment",
            "load_id",
            unique=True,
            postgresql_where="is_active IS TRUE",
        ),
        Index("ix_load_assignment_driver", "driver_id"),
    )

    load_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load.id", ondelete="CASCADE"),
        nullable=False,
    )
    driver_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("driver.id", ondelete="RESTRICT"),
        nullable=False,
    )
    tractor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("equipment_unit.id", ondelete="SET NULL"),
        nullable=True,
    )
    trailer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("equipment_unit.id", ondelete="SET NULL"),
        nullable=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    load: Mapped[Load] = relationship("Load", back_populates="assignments")


# ── 9. Load Event ─────────────────────────────────────────────────────────────

LOAD_EVENT_TYPES = ("status", "note", "flag", "system")


class LoadEvent(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """An event log entry in a load's audit timeline."""

    __tablename__ = "load_event"
    __table_args__ = (
        CheckConstraint(
            f"event_type IN {LOAD_EVENT_TYPES}",
            name="ck_load_event_valid_type",
        ),
        Index("ix_load_event_org_load_time", "organization_id", "load_id", "occurred_at"),
    )

    load_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    actor_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    load: Mapped[Load] = relationship("Load", back_populates="events")
