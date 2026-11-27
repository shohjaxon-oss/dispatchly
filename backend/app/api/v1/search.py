"""Global Search API Router (Step 08.2)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_session
from app.schemas.search import SearchGroupedResponse
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=SearchGroupedResponse)
async def global_search(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    q: str = Query(..., min_length=1, max_length=120, description="Search query string"),
    types: list[str] | None = Query(default=None, description="Filter entity types"),
    limit: int = Query(default=10, ge=1, le=50),
) -> SearchGroupedResponse:
    """Execute typed, tenant-scoped cross-entity search."""
    svc = SearchService(
        db=db,
        organization_id=user.org_id,
        user_role=user.role,
    )
    return await svc.search(
        query=q,
        entity_types=types,
        limit_per_group=limit,
    )
