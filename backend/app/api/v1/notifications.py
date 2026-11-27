"""Notification Center API Router (Step 08.1)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_session
from app.schemas.notification import (
    MarkReadRequest,
    NotificationDeliveryLogItem,
    NotificationItem,
    NotificationListResponse,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    UnreadCountResponse,
)
from app.services.notification.service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _notif_svc(db: Annotated[AsyncSession, Depends(get_session)]) -> NotificationService:
    return NotificationService(db=db)


@router.get("", response_model=NotificationListResponse)
async def list_notifications(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[NotificationService, Depends(_notif_svc)],
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> NotificationListResponse:
    """List notifications for current user with tenant isolation."""
    items, total, unread_count = await svc.list_notifications(
        user_id=user.user_id,
        organization_id=user.org_id,
        unread_only=unread_only,
        limit=limit,
        offset=offset,
    )
    return NotificationListResponse(
        items=[NotificationItem.model_validate(it) for it in items],
        total=total,
        unread_count=unread_count,
    )


@router.get("/unread-count", response_model=UnreadCountResponse)
async def get_unread_count(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[NotificationService, Depends(_notif_svc)],
) -> UnreadCountResponse:
    """Get the current count of unread notifications for badge display."""
    count = await svc.get_unread_count(user_id=user.user_id, organization_id=user.org_id)
    return UnreadCountResponse(unread_count=count)


@router.patch("/{notification_id}/read", status_code=status.HTTP_200_OK)
async def mark_single_read(
    notification_id: uuid.UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[NotificationService, Depends(_notif_svc)],
) -> dict[str, Any]:
    """Mark a single notification as read."""
    updated = await svc.mark_as_read(
        notification_ids=[notification_id],
        user_id=user.user_id,
        organization_id=user.org_id,
    )
    if updated == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found or access denied.",
        )
    return {"status": "ok", "updated": updated}


@router.post("/mark-all-read", status_code=status.HTTP_200_OK)
async def mark_all_read(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[NotificationService, Depends(_notif_svc)],
) -> dict[str, Any]:
    """Mark all unread notifications for current user as read."""
    updated = await svc.mark_all_as_read(
        user_id=user.user_id,
        organization_id=user.org_id,
    )
    return {"status": "ok", "updated": updated}


@router.get("/preferences", response_model=NotificationPreferenceResponse)
async def get_preferences(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[NotificationService, Depends(_notif_svc)],
) -> NotificationPreferenceResponse:
    """Get user's notification delivery schedule and channel preferences."""
    pref = await svc.get_or_create_preference(user_id=user.user_id, organization_id=user.org_id)
    return NotificationPreferenceResponse.model_validate(pref)


@router.put("/preferences", response_model=NotificationPreferenceResponse)
async def update_preferences(
    payload: NotificationPreferenceUpdate,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[NotificationService, Depends(_notif_svc)],
) -> NotificationPreferenceResponse:
    """Update quiet hours, digest mode, snooze, and channel preferences."""
    pref = await svc.update_preference(
        user_id=user.user_id,
        organization_id=user.org_id,
        quiet_hours_enabled=payload.quiet_hours_enabled,
        quiet_hours_start=payload.quiet_hours_start,
        quiet_hours_end=payload.quiet_hours_end,
        timezone=payload.timezone,
        digest_mode=payload.digest_mode,
        telegram_chat_id=payload.telegram_chat_id,
        channel_preferences=payload.channel_preferences,
        snooze_minutes=payload.snooze_minutes,
    )
    return NotificationPreferenceResponse.model_validate(pref)


@router.get("/delivery-logs", response_model=list[NotificationDeliveryLogItem])
async def get_delivery_logs(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[NotificationService, Depends(_notif_svc)],
    limit: int = Query(default=50, ge=1, le=100),
) -> list[NotificationDeliveryLogItem]:
    """Admin view for notification delivery logs across channels."""
    if user.role not in ("admin", "owner"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required to view notification delivery logs.",
        )
    logs = await svc.get_delivery_logs(organization_id=user.org_id, limit=limit)
    return [NotificationDeliveryLogItem.model_validate(log) for log in logs]
