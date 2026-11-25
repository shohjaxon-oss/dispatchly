"""Driver API router."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.domain import (
    DriverCreate,
    DriverListResponse,
    DriverResponse,
    DriverUpdate,
)
from app.services.driver_service import DriverService

router = APIRouter(prefix="/drivers", tags=["drivers"])


def _svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> DriverService:
    return DriverService(db, user.org_id)


@router.get("", response_model=DriverListResponse)
async def list_drivers(
    svc: Annotated[DriverService, Depends(_svc)],
    carrier_id: uuid.UUID | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> DriverListResponse:
    items, total = await svc.list(
        carrier_id=carrier_id, is_active=is_active, search=search, limit=limit, offset=offset
    )
    return DriverListResponse(
        items=[DriverResponse.model_validate(d) for d in items],
        total=total,
    )


@router.post("", response_model=DriverResponse, status_code=201)
async def create_driver(
    body: DriverCreate,
    svc: Annotated[DriverService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> DriverResponse:
    driver = await svc.create(body)
    return DriverResponse.model_validate(driver)


@router.get("/{id}", response_model=DriverResponse)
async def get_driver(
    id: uuid.UUID,
    svc: Annotated[DriverService, Depends(_svc)],
) -> DriverResponse:
    driver = await svc.get_by_id(id)
    return DriverResponse.model_validate(driver)


@router.put("/{id}", response_model=DriverResponse)
async def update_driver(
    id: uuid.UUID,
    body: DriverUpdate,
    svc: Annotated[DriverService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> DriverResponse:
    driver = await svc.update(id, body)
    return DriverResponse.model_validate(driver)


@router.delete("/{id}", status_code=204)
async def delete_driver(
    id: uuid.UUID,
    svc: Annotated[DriverService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> None:
    await svc.delete(id)
