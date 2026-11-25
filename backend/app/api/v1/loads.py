"""Loads API router — multi-stop routing, rates, assignments, and state transitions."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.domain import (
    LoadAssignmentCreate,
    LoadAssignmentResponse,
    LoadCreate,
    LoadListResponse,
    LoadRateItemCreate,
    LoadRateItemResponse,
    LoadResponse,
    LoadStopCreate,
    LoadStopResponse,
    LoadTransitionRequest,
    LoadUpdate,
)
from app.services.load_service import LoadService

router = APIRouter(prefix="/loads", tags=["loads"])


def _svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> LoadService:
    return LoadService(db, user.org_id)


@router.get("", response_model=LoadListResponse)
async def list_loads(
    svc: Annotated[LoadService, Depends(_svc)],
    status: str | None = None,
    search: str | None = None,
    carrier_id: uuid.UUID | None = None,
    broker_id: uuid.UUID | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> LoadListResponse:
    items, total = await svc.list(
        status=status,
        search=search,
        carrier_id=carrier_id,
        broker_id=broker_id,
        limit=limit,
        offset=offset,
    )
    return LoadListResponse(
        items=[LoadResponse.model_validate(ld) for ld in items],
        total=total,
    )


@router.post("", response_model=LoadResponse, status_code=201)
async def create_load(
    body: LoadCreate,
    svc: Annotated[LoadService, Depends(_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> LoadResponse:
    load = await svc.create(body, actor_id=user.user_id, actor_email=user.email)
    return LoadResponse.model_validate(load)


@router.get("/{id}", response_model=LoadResponse)
async def get_load(
    id: uuid.UUID,
    svc: Annotated[LoadService, Depends(_svc)],
) -> LoadResponse:
    load = await svc.get_by_id(id)
    return LoadResponse.model_validate(load)


@router.put("/{id}", response_model=LoadResponse)
async def update_load(
    id: uuid.UUID,
    body: LoadUpdate,
    svc: Annotated[LoadService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
    if_match: int | None = Header(None, alias="If-Match"),
) -> LoadResponse:
    load = await svc.update(id, body, if_match_version=if_match)
    return LoadResponse.model_validate(load)


@router.post("/{id}/stops", response_model=LoadStopResponse, status_code=201)
async def add_load_stop(
    id: uuid.UUID,
    body: LoadStopCreate,
    svc: Annotated[LoadService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> LoadStopResponse:
    stop = await svc.add_stop(id, body)
    return LoadStopResponse.model_validate(stop)


@router.post("/{id}/rates", response_model=LoadRateItemResponse, status_code=201)
async def add_load_rate(
    id: uuid.UUID,
    body: LoadRateItemCreate,
    svc: Annotated[LoadService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> LoadRateItemResponse:
    item = await svc.add_rate_item(id, body)
    return LoadRateItemResponse.model_validate(item)


@router.post("/{id}/assign", response_model=LoadAssignmentResponse, status_code=201)
async def assign_load_driver(
    id: uuid.UUID,
    body: LoadAssignmentCreate,
    svc: Annotated[LoadService, Depends(_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> LoadAssignmentResponse:
    assignment = await svc.assign(id, body, actor_id=user.user_id, actor_email=user.email)
    return LoadAssignmentResponse.model_validate(assignment)


@router.post("/{id}/transition", response_model=LoadResponse)
async def transition_load_status(
    id: uuid.UUID,
    body: LoadTransitionRequest,
    svc: Annotated[LoadService, Depends(_svc)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> LoadResponse:
    load = await svc.transition(
        id,
        body.target_status,
        actor_id=user.user_id,
        actor_email=user.email,
        user_role=user.role,
        reason=body.reason,
    )
    return LoadResponse.model_validate(load)


@router.delete("/{id}", status_code=204)
async def delete_load(
    id: uuid.UUID,
    svc: Annotated[LoadService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> None:
    await svc.delete(id)
