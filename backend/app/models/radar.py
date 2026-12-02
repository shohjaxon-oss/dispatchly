"""ORM models for Saved Lane Radar and Matches (Step 08.5)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TenantMixin, TimestampMixin, UUIDMixin


class SavedLaneSearch(Base, UUIDMixin, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Tenant-configured saved lane filter evaluated against incoming tenant loads."""

    __tablename__ = "saved_lane_search"
    __table_args__ = (
        Index("ix_saved_lane_org_active", "organization_id", "is_active"),
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    origin_states: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )
    dest_states: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )
    equipment_types: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )
    min_rpm: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    broker_ids: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )
    window_days: Mapped[int] = mapped_column(Integer, default=7, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_account.id", ondelete="SET NULL"),
        nullable=True,
    )


class LaneMatch(Base, UUIDMixin, TenantMixin, TimestampMixin):
    """Recorded match between a tenant's own load and a SavedLaneSearch rule."""

    __tablename__ = "lane_match"
    __table_args__ = (
        Index(
            "uq_lane_match_search_load",
            "organization_id",
            "saved_search_id",
            "load_id",
            unique=True,
        ),
        Index("ix_lane_match_org_time", "organization_id", "matched_at"),
    )

    saved_search_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("saved_lane_search.id", ondelete="CASCADE"),
        nullable=False,
    )
    load_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("load.id", ondelete="CASCADE"),
        nullable=False,
    )
    rpm_computed: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    explanation: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )
    matched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
