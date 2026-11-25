"""Equipment Unit API router."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.domain import (
    EquipmentCreate,
    EquipmentListResponse,
    EquipmentResponse,
    EquipmentUpdate,
)
from app.services.equipment_service import EquipmentService

router = APIRouter(prefix="/equipment", tags=["equipment"])


def _svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> EquipmentService:
    return EquipmentService(db, user.org_id)


@router.get("", response_model=EquipmentListResponse)
async def list_equipment(
    svc: Annotated[EquipmentService, Depends(_svc)],
    carrier_id: uuid.UUID | None = None,
    unit_type: str | None = None,
    is_active: bool | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> EquipmentListResponse:
    items, total = await svc.list(
        carrier_id=carrier_id, unit_type=unit_type, is_active=is_active, limit=limit, offset=offset
    )
    return EquipmentListResponse(
        items=[EquipmentResponse.model_validate(e) for e in items],
        total=total,
    )


@router.post("", response_model=EquipmentResponse, status_code=201)
async def create_equipment(
    body: EquipmentCreate,
    svc: Annotated[EquipmentService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> EquipmentResponse:
    unit = await svc.create(body)
    return EquipmentResponse.model_validate(unit)


@router.get("/{id}", response_model=EquipmentResponse)
async def get_equipment(
    id: uuid.UUID,
    svc: Annotated[EquipmentService, Depends(_svc)],
) -> EquipmentResponse:
    unit = await svc.get_by_id(id)
    return EquipmentResponse.model_validate(unit)


@router.put("/{id}", response_model=EquipmentResponse)
async def update_equipment(
    id: uuid.UUID,
    body: EquipmentUpdate,
    svc: Annotated[EquipmentService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> EquipmentResponse:
    unit = await svc.update(id, body)
    return EquipmentResponse.model_validate(unit)


@router.delete("/{id}", status_code=204)
async def delete_equipment(
    id: uuid.UUID,
    svc: Annotated[EquipmentService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> None:
    await svc.delete(id)
