"""Broker and Broker Contact API router."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.domain import (
    BrokerContactCreate,
    BrokerContactResponse,
    BrokerCreate,
    BrokerListResponse,
    BrokerResponse,
    BrokerUpdate,
)
from app.services.broker_service import BrokerService

router = APIRouter(prefix="/brokers", tags=["brokers"])


def _svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> BrokerService:
    return BrokerService(db, user.org_id)


@router.get("", response_model=BrokerListResponse)
async def list_brokers(
    svc: Annotated[BrokerService, Depends(_svc)],
    search: str | None = None,
    verification_status: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> BrokerListResponse:
    items, total = await svc.list(
        search=search, verification_status=verification_status, limit=limit, offset=offset
    )
    return BrokerListResponse(
        items=[BrokerResponse.model_validate(b) for b in items],
        total=total,
    )


@router.post("", response_model=BrokerResponse, status_code=201)
async def create_broker(
    body: BrokerCreate,
    svc: Annotated[BrokerService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> BrokerResponse:
    broker = await svc.create(body)
    return BrokerResponse.model_validate(broker)


@router.get("/{id}", response_model=BrokerResponse)
async def get_broker(
    id: uuid.UUID,
    svc: Annotated[BrokerService, Depends(_svc)],
) -> BrokerResponse:
    broker = await svc.get_by_id(id)
    return BrokerResponse.model_validate(broker)


@router.put("/{id}", response_model=BrokerResponse)
async def update_broker(
    id: uuid.UUID,
    body: BrokerUpdate,
    svc: Annotated[BrokerService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
    if_match: int | None = Header(None, alias="If-Match"),
) -> BrokerResponse:
    broker = await svc.update(id, body, if_match_version=if_match)
    return BrokerResponse.model_validate(broker)


@router.post("/{id}/contacts", response_model=BrokerContactResponse, status_code=201)
async def add_broker_contact(
    id: uuid.UUID,
    body: BrokerContactCreate,
    svc: Annotated[BrokerService, Depends(_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> BrokerContactResponse:
    contact = await svc.add_contact(id, body)
    return BrokerContactResponse.model_validate(contact)
