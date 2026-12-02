"""Saved Lane Radar & Broker Scorecard API router (Step 08.5)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.radar import (
    BrokerScorecardResponse,
    LaneMatchResponse,
    SavedLaneSearchCreate,
    SavedLaneSearchResponse,
)
from app.services.radar.service import RadarAndScorecardService

router = APIRouter(tags=["radar-scorecards"])


def _radar_svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> RadarAndScorecardService:
    return RadarAndScorecardService(db=db, organization_id=user.org_id)


@router.get("/radar/searches", response_model=list[SavedLaneSearchResponse])
async def list_saved_searches(
    svc: Annotated[RadarAndScorecardService, Depends(_radar_svc)],
) -> list[SavedLaneSearchResponse]:
    """List tenant's saved lane radar searches."""
    rules = await svc.list_saved_searches()
    return [SavedLaneSearchResponse.model_validate(r) for r in rules]


@router.post("/radar/searches", response_model=SavedLaneSearchResponse, status_code=201)
async def create_saved_search(
    body: SavedLaneSearchCreate,
    svc: Annotated[RadarAndScorecardService, Depends(_radar_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> SavedLaneSearchResponse:
    """Create a saved lane search evaluated against tenant's own ingested loads."""
    rule = await svc.create_saved_search(body, actor_id=user.user_id)
    return SavedLaneSearchResponse.model_validate(rule)


@router.delete("/radar/searches/{search_id}", status_code=204)
async def delete_saved_search(
    search_id: uuid.UUID,
    svc: Annotated[RadarAndScorecardService, Depends(_radar_svc)],
    _: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> None:
    """Delete a saved lane radar search."""
    await svc.delete_saved_search(search_id)


@router.get("/radar/matches", response_model=list[LaneMatchResponse])
async def list_radar_matches(
    svc: Annotated[RadarAndScorecardService, Depends(_radar_svc)],
    limit: int = Query(50, ge=1, le=200),
) -> list[LaneMatchResponse]:
    """List recent matches from tenant's own ingested loads."""
    pairs = await svc.list_matches(limit=limit)
    out: list[LaneMatchResponse] = []
    for m, name in pairs:
        resp = LaneMatchResponse.model_validate(m)
        resp.saved_search_name = name
        out.append(resp)
    return out


@router.get("/brokers/{broker_id}/scorecard", response_model=BrokerScorecardResponse)
async def get_broker_scorecard(
    broker_id: uuid.UUID,
    svc: Annotated[RadarAndScorecardService, Depends(_radar_svc)],
    period_days: int = Query(180, ge=7, le=730),
    min_sample_size: int = Query(3, ge=1, le=50),
) -> BrokerScorecardResponse:
    """Compute broker scorecard strictly from tenant history with sample counts and insufficient-data states."""
    return await svc.compute_broker_scorecard(
        broker_id=broker_id,
        period_days=period_days,
        min_sample_size=min_sample_size,
    )
