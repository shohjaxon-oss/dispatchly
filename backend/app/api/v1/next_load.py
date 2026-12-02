"""Next-Load Deadhead Assistant API router (Step 08.6)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.next_load import (
    DraftNextLoadRequest,
    DraftNextLoadResponse,
    NextLoadRecommendRequest,
    NextLoadRecommendResponse,
)
from app.services.next_load.service import NextLoadAssistantService

router = APIRouter(prefix="/next-load", tags=["next-load"])


def _nl_svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> NextLoadAssistantService:
    return NextLoadAssistantService(db=db, organization_id=user.org_id)


@router.post("/recommend", response_model=NextLoadRecommendResponse)
async def recommend_next_loads(
    body: NextLoadRecommendRequest,
    svc: Annotated[NextLoadAssistantService, Depends(_nl_svc)],
) -> NextLoadRecommendResponse:
    """Rank tenant's unassigned loads by net profit and deadhead without modeling HOS."""
    return await svc.recommend(body)


@router.post("/draft-assignment", response_model=DraftNextLoadResponse, status_code=201)
async def create_next_load_draft(
    body: DraftNextLoadRequest,
    svc: Annotated[NextLoadAssistantService, Depends(_nl_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> DraftNextLoadResponse:
    """Create a draft next-load assignment requiring explicit dispatcher confirmation."""
    return await svc.create_draft_assignment(
        req=body, actor_id=user.user_id, actor_email=user.email
    )
