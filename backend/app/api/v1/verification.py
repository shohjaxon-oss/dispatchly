"""API endpoints for Broker Verification and Fraud Signals."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.verification import (
    BrokerVerificationResponse,
    ManualOverrideRequest,
)
from app.services.verification.service import VerificationService

router = APIRouter(prefix="/brokers", tags=["verification"])


def _svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> VerificationService:
    return VerificationService(db, user.org_id)


@router.get("/{broker_id}/verification", response_model=BrokerVerificationResponse)
async def get_broker_verification(
    broker_id: uuid.UUID,
    svc: Annotated[VerificationService, Depends(_svc)],
) -> BrokerVerificationResponse:
    """Returns the latest official FMCSA verification snapshot for a broker."""
    res = await svc.get_latest_verification(broker_id)
    if not res:
        # Trigger verification if never verified
        try:
            res = await svc.verify_broker(broker_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
    return BrokerVerificationResponse.model_validate(res)


@router.post("/{broker_id}/verify", response_model=BrokerVerificationResponse)
async def verify_broker_now(
    broker_id: uuid.UUID,
    svc: Annotated[VerificationService, Depends(_svc)],
    force: bool = Query(default=True),
) -> BrokerVerificationResponse:
    """Forces an immediate official re-verification check against FMCSA registry."""
    try:
        res = await svc.verify_broker(broker_id, force_refresh=force)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return BrokerVerificationResponse.model_validate(res)


@router.get("/{broker_id}/verification/history", response_model=list[BrokerVerificationResponse])
async def get_verification_history(
    broker_id: uuid.UUID,
    svc: Annotated[VerificationService, Depends(_svc)],
) -> list[BrokerVerificationResponse]:
    """Returns immutable history of all verification checks performed on this broker."""
    records = await svc.get_verification_history(broker_id)
    return [BrokerVerificationResponse.model_validate(r) for r in records]


@router.post(
    "/{broker_id}/verification/override",
    response_model=BrokerVerificationResponse,
    dependencies=[Depends(require_role("owner", "admin", "supervisor"))],
)
async def override_verification(
    broker_id: uuid.UUID,
    payload: ManualOverrideRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[VerificationService, Depends(_svc)],
) -> BrokerVerificationResponse:
    """Supervisor override of broker verification with permanent audit logging."""
    try:
        res = await svc.manual_override(
            broker_id=broker_id,
            status=payload.status,
            reason=payload.reason,
            user_id=user.user_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return BrokerVerificationResponse.model_validate(res)
