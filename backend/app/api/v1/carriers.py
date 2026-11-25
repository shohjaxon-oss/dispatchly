"""Carrier Client API router."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.domain import (
    CarrierCreate,
    CarrierListResponse,
    CarrierResponse,
    CarrierUpdate,
)
from app.services.carrier_service import CarrierService

router = APIRouter(prefix="/carriers", tags=["carriers"])


def _svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CarrierService:
    return CarrierService(db, user.org_id)


@router.get("", response_model=CarrierListResponse)
async def list_carriers(
    svc: Annotated[CarrierService, Depends(_svc)],
    status: str | None = None,
    search: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> CarrierListResponse:
    items, total = await svc.list(status=status, search=search, limit=limit, offset=offset)
    return CarrierListResponse(
        items=[CarrierResponse.model_validate(c) for c in items],
        total=total,
    )


@router.post("", response_model=CarrierResponse, status_code=201)
async def create_carrier(
    body: CarrierCreate,
    svc: Annotated[CarrierService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> CarrierResponse:
    carrier = await svc.create(body)
    return CarrierResponse.model_validate(carrier)


@router.get("/{id}", response_model=CarrierResponse)
async def get_carrier(
    id: uuid.UUID,
    svc: Annotated[CarrierService, Depends(_svc)],
) -> CarrierResponse:
    carrier = await svc.get_by_id(id)
    return CarrierResponse.model_validate(carrier)


@router.put("/{id}", response_model=CarrierResponse)
async def update_carrier(
    id: uuid.UUID,
    body: CarrierUpdate,
    svc: Annotated[CarrierService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
    if_match: int | None = Header(None, alias="If-Match"),
) -> CarrierResponse:
    carrier = await svc.update(id, body, if_match_version=if_match)
    return CarrierResponse.model_validate(carrier)


@router.delete("/{id}", status_code=204)
async def delete_carrier(
    id: uuid.UUID,
    svc: Annotated[CarrierService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> None:
    await svc.delete(id)
