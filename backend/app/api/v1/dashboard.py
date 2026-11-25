"""Dashboard Summary API router."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_session
from app.schemas.domain import DashboardSummaryResponse
from app.services.load_service import LoadService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> LoadService:
    return LoadService(db, user.org_id)


@router.get("/summary", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(
    svc: Annotated[LoadService, Depends(_svc)],
) -> DashboardSummaryResponse:
    return await svc.get_dashboard_summary()
