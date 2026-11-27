"""Tenant Lane and Rate Analytics API router (Step 06)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_session
from app.schemas.analytics import BrokerRateSummary, LaneDetailResponse, LaneSummary
from app.services.analytics.lanes import LaneAnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _analytics_svc(
    db: Annotated[AsyncSession, Depends(get_session)],
) -> LaneAnalyticsService:
    return LaneAnalyticsService(db)


@router.get("/lanes", response_model=list[LaneSummary])
async def list_lanes(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[LaneAnalyticsService, Depends(_analytics_svc)],
    lookback_days: int = Query(90, ge=7, le=365),
) -> list[LaneSummary]:
    """Retrieve tenant historical lane summaries with sample size and rate distributions."""
    return await svc.get_lane_summaries(user.org_id, lookback_days=lookback_days)


@router.get("/lanes/{origin_state}/{dest_state}", response_model=LaneDetailResponse)
async def get_lane_detail(
    origin_state: str,
    dest_state: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[LaneAnalyticsService, Depends(_analytics_svc)],
    lookback_days: int = Query(90, ge=7, le=365),
) -> LaneDetailResponse:
    """Retrieve detailed rate distribution and historical shipments for an origin-destination state pair."""
    return await svc.get_lane_detail(
        user.org_id,
        origin_state=origin_state,
        dest_state=dest_state,
        lookback_days=lookback_days,
    )


@router.get("/brokers/{broker_id}/rates", response_model=BrokerRateSummary)
async def get_broker_rates(
    broker_id: uuid.UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[LaneAnalyticsService, Depends(_analytics_svc)],
    lookback_days: int = Query(180, ge=14, le=365),
) -> BrokerRateSummary:
    """Retrieve tenant's historical rates booked with a specific broker."""
    return await svc.get_broker_rates(
        user.org_id,
        broker_id=broker_id,
        lookback_days=lookback_days,
    )
