"""Domain schema — Carrier, Driver, Equipment, Broker, Load, Stops, Rates, Assignments, Events.

Revision ID: 0002_domain_schema
Revises: 0001_initial_schema
Create Date: 2026-11-25 15:30:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_domain_schema"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 0. Trigram extension for fuzzy search
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")

    # 1. carrier_client
    op.create_table(
        "carrier_client",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("legal_name", sa.String(length=255), nullable=False),
        sa.Column("mc_number", sa.String(length=20), nullable=True),
        sa.Column("dot_number", sa.String(length=20), nullable=True),
        sa.Column("contact_email", sa.String(length=255), nullable=True),
        sa.Column("contact_phone", sa.String(length=30), nullable=True),
        sa.Column(
            "payment_terms",
            sa.String(length=50),
            server_default="quickpay_2_percent",
            nullable=False,
        ),
        sa.Column("factoring_company", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=30), server_default="active", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_carrier_org_status", "carrier_client", ["organization_id", "status"])
    op.create_index("ix_carrier_org_mc", "carrier_client", ["organization_id", "mc_number"])
    op.execute(
        "CREATE INDEX ix_carrier_name_trgm ON carrier_client USING gin (legal_name gin_trgm_ops);"
    )

    # 2. driver
    op.create_table(
        "driver",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("carrier_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("language", sa.String(length=10), server_default="uz", nullable=False),
        sa.Column("license_number", sa.String(length=50), nullable=True),
        sa.Column("license_expires_at", sa.Date(), nullable=True),
        sa.Column("telegram_chat_id", sa.String(length=50), nullable=True),
        sa.Column(
            "telegram_link_state", sa.String(length=30), server_default="unlinked", nullable=False
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["carrier_id"], ["carrier_client.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_driver_org_carrier", "driver", ["organization_id", "carrier_id"])
    op.create_index("ix_driver_org_telegram", "driver", ["organization_id", "telegram_chat_id"])

    # 3. equipment_unit
    op.create_table(
        "equipment_unit",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("carrier_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("unit_type", sa.String(length=20), nullable=False),
        sa.Column("unit_number", sa.String(length=50), nullable=False),
        sa.Column("equipment_type", sa.String(length=50), server_default="dry_van", nullable=False),
        sa.Column("max_weight_lbs", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("length_ft", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["carrier_id"], ["carrier_client.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_equipment_org_carrier", "equipment_unit", ["organization_id", "carrier_id"])
    op.create_index(
        "ix_equipment_org_type",
        "equipment_unit",
        ["organization_id", "unit_type", "equipment_type"],
    )

    # 4. broker
    op.create_table(
        "broker",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("mc_number", sa.String(length=20), nullable=True),
        sa.Column("dot_number", sa.String(length=20), nullable=True),
        sa.Column(
            "verification_status", sa.String(length=30), server_default="unknown", nullable=False
        ),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("credit_score", sa.Integer(), nullable=True),
        sa.Column("dnu_reason", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_broker_org_name", "broker", ["organization_id", "name"])
    op.create_index("ix_broker_org_mc", "broker", ["organization_id", "mc_number"])
    op.execute("CREATE INDEX ix_broker_name_trgm ON broker USING gin (name gin_trgm_ops);")

    # 5. broker_contact
    op.create_table(
        "broker_contact",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("broker_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("role", sa.String(length=50), server_default="rep", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["broker_id"], ["broker.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_broker_contact_org_broker", "broker_contact", ["organization_id", "broker_id"]
    )

    # 6. load
    op.create_table(
        "load",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("carrier_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("broker_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "reference_numbers",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column("status", sa.String(length=30), server_default="new", nullable=False),
        sa.Column("equipment_type", sa.String(length=50), server_default="dry_van", nullable=False),
        sa.Column("weight_lbs", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("piece_count", sa.Integer(), nullable=True),
        sa.Column("commodity", sa.String(length=255), nullable=True),
        sa.Column("temperature_f", sa.Numeric(precision=5, scale=1), nullable=True),
        sa.Column("target_rate", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("target_rpm", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("currency", sa.String(length=3), server_default="USD", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('new','negotiating','booked','picked_up','in_transit','delivered','invoiced','paid','problem','cancelled')",
            name="ck_load_valid_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["carrier_id"], ["carrier_client.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["broker_id"], ["broker.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_load_org_status_updated", "load", ["organization_id", "status", "updated_at"]
    )
    op.create_index("ix_load_org_carrier", "load", ["organization_id", "carrier_id"])
    op.create_index("ix_load_org_broker", "load", ["organization_id", "broker_id"])
    op.execute("CREATE INDEX ix_load_commodity_trgm ON load USING gin (commodity gin_trgm_ops);")

    # 7. load_stop
    op.create_table(
        "load_stop",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("load_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("stop_sequence", sa.Integer(), nullable=False),
        sa.Column("stop_type", sa.String(length=20), nullable=False),
        sa.Column("address_raw", sa.String(length=500), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=10), nullable=False),
        sa.Column("postal_code", sa.String(length=20), nullable=True),
        sa.Column("country", sa.String(length=10), server_default="USA", nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("appointment_ref", sa.String(length=100), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("window_end >= window_start", name="ck_load_stop_valid_window"),
        sa.CheckConstraint("stop_type IN ('pickup', 'delivery')", name="ck_load_stop_type"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["load_id"], ["load.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_load_stop_org_load",
        "load_stop",
        ["organization_id", "load_id", "stop_sequence"],
        unique=True,
    )

    # 8. load_rate_item
    op.create_table(
        "load_rate_item",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("load_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("item_type", sa.String(length=30), nullable=False),
        sa.Column("amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default="USD", nullable=False),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "item_type IN ('linehaul', 'fuel_surcharge', 'detention', 'lumper', 'tonu', 'other')",
            name="ck_rate_item_valid_type",
        ),
        sa.CheckConstraint("amount >= 0", name="ck_rate_item_non_negative"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["load_id"], ["load.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_rate_item_org_load", "load_rate_item", ["organization_id", "load_id"])

    # 9. load_assignment
    op.create_table(
        "load_assignment",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("load_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("driver_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tractor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("trailer_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["driver_id"], ["driver.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["load_id"], ["load.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tractor_id"], ["equipment_unit.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["trailer_id"], ["equipment_unit.id"], ondelete="SET NULL"),
    )
    op.create_index(
        "uq_load_single_active_assignment",
        "load_assignment",
        ["load_id"],
        unique=True,
        postgresql_where=sa.text("is_active IS TRUE"),
    )
    op.create_index("ix_load_assignment_driver", "load_assignment", ["driver_id"])

    # 10. load_event
    op.create_table(
        "load_event",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("load_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_type", sa.String(length=30), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("actor_email", sa.String(length=255), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "payload", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "event_type IN ('status', 'note', 'flag', 'system')",
            name="ck_load_event_valid_type",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["load_id"], ["load.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_load_event_org_load_time", "load_event", ["organization_id", "load_id", "occurred_at"]
    )

    # ── Tenant RLS Policies on ALL 10 Tables ──────────────────────────────────
    tables = [
        "carrier_client",
        "driver",
        "equipment_unit",
        "broker",
        "broker_contact",
        "load",
        "load_stop",
        "load_rate_item",
        "load_assignment",
        "load_event",
    ]
    for table in tables:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;")
        op.execute(f"""
            CREATE POLICY tenant_isolation_{table} ON {table}
                FOR ALL
                USING (organization_id = NULLIF(current_setting('app.org_id', true), '')::uuid)
                WITH CHECK (organization_id = NULLIF(current_setting('app.org_id', true), '')::uuid);
        """)


def downgrade() -> None:
    tables = [
        "load_event",
        "load_assignment",
        "load_rate_item",
        "load_stop",
        "load",
        "broker_contact",
        "broker",
        "equipment_unit",
        "driver",
        "carrier_client",
    ]
    for table in tables:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table};")
        op.drop_table(table)
