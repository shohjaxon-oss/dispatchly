"""Telegram Bot Webhook & Driver Linking API (Step 07)."""

from __future__ import annotations

import datetime
import os
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.core.config import get_settings
from app.db.session import get_session
from app.models.telegram import DriverChannel
from app.schemas.telegram import (
    DriverChannelResponse,
    LinkTokenResponse,
    WebhookResponse,
)
from app.services.telegram.service import TelegramDriverService

router = APIRouter(tags=["telegram"])


def _tg_service(
    db: Annotated[AsyncSession, Depends(get_session)],
) -> TelegramDriverService:
    return TelegramDriverService(db=db)


# ── 1. Telegram Webhook (Publicly accessible with Secret Token verification) ───


@router.post("/telegram/webhook", response_model=WebhookResponse)
async def telegram_webhook(
    request: Request,
    svc: Annotated[TelegramDriverService, Depends(_tg_service)],
    x_telegram_bot_api_secret_token: Annotated[str | None, Header(alias="X-Telegram-Bot-Api-Secret-Token")] = None,
) -> WebhookResponse:
    """Ingests official Telegram Bot API updates.

    Enforces secret token verification, atomic update_id deduplication,
    and dispatches driver onboarding, commands, GPS pings, and photo documents.
    """
    settings = get_settings()
    configured_secret = (
        getattr(settings, "telegram_webhook_secret", None)
        or os.getenv("YOLBARS_TELEGRAM_WEBHOOK_SECRET")
        or "dev_telegram_secret"
    )

    env = getattr(settings, "environment", "development")
    if os.getenv("ENVIRONMENT") == "production" or os.getenv("YOLBARS_ENVIRONMENT") == "production":
        env = "production"

    if env == "production" and (not configured_secret or configured_secret == "dev_telegram_secret"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="TELEGRAM_WEBHOOK_SECRET must be configured in production environment.",
        )

    if x_telegram_bot_api_secret_token != configured_secret:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing Telegram webhook secret token.",
        )

    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Malformed JSON body") from exc

    update_id = payload.get("update_id")
    if update_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing update_id")

    # Deduplication check
    if await svc.is_duplicate_update(update_id):
        return WebhookResponse(ok=True, duplicate=True, action_taken="ignored_duplicate")

    # Record update in deduplication log
    update_type = "unknown"
    user_id = None
    chat_id = None

    if "message" in payload:
        update_type = "message"
        msg = payload["message"]
        user_id = msg.get("from", {}).get("id")
        chat_id = msg.get("chat", {}).get("id")
    elif "edited_message" in payload:
        update_type = "edited_message"
        msg = payload["edited_message"]
        user_id = msg.get("from", {}).get("id")
        chat_id = msg.get("chat", {}).get("id")
    elif "callback_query" in payload:
        update_type = "callback_query"
        cb = payload["callback_query"]
        user_id = cb.get("from", {}).get("id")
        chat_id = cb.get("message", {}).get("chat", {}).get("id")
    elif "my_chat_member" in payload:
        update_type = "my_chat_member"
        mcm = payload["my_chat_member"]
        user_id = mcm.get("from", {}).get("id")
        chat_id = mcm.get("chat", {}).get("id")

    await svc.record_update(update_id=update_id, update_type=update_type, user_id=user_id, chat_id=chat_id)

    action_taken = "none"

    # Handle chat member blocked / unblocked
    if update_type == "my_chat_member" and user_id:
        new_status = payload["my_chat_member"].get("new_chat_member", {}).get("status", "")
        await svc.handle_chat_member_update(telegram_user_id=user_id, new_status=new_status)
        action_taken = f"chat_member_{new_status}"

    # Handle text messages
    elif update_type in ("message", "edited_message"):
        msg = payload.get("message") or payload.get("edited_message", {})
        text = (msg.get("text") or "").strip()

        if text.startswith("/start"):
            parts = text.split(maxsplit=1)
            if len(parts) > 1 and user_id and chat_id:
                raw_token = parts[1].strip()
                username = msg.get("from", {}).get("username")
                try:
                    await svc.bind_driver_by_token(
                        raw_token=raw_token,
                        telegram_user_id=user_id,
                        telegram_chat_id=chat_id,
                        telegram_username=username,
                    )
                    action_taken = "bound_driver_prompt_consent"
                except ValueError as err:
                    action_taken = f"bind_failed: {err}"
            else:
                action_taken = "start_without_token"

        elif text in ("/stop", "/delete_my_data") and user_id:
            await svc.revoke_consent(telegram_user_id=user_id, purge_location=True)
            action_taken = "consent_revoked"

        elif "location" in msg and user_id:
            loc = msg["location"]
            is_live = "live_period" in loc or update_type == "edited_message"
            await svc.handle_location_ping(
                telegram_user_id=user_id,
                latitude=float(loc["latitude"]),
                longitude=float(loc["longitude"]),
                accuracy_m=float(loc.get("horizontal_accuracy", 0)) if loc.get("horizontal_accuracy") else None,
                is_live=is_live,
            )
            action_taken = "location_recorded"

    # Handle inline button callbacks
    elif update_type == "callback_query" and user_id:
        cb = payload["callback_query"]
        cb_data = cb.get("data", "")
        if cb_data.startswith("consent:agree:"):
            lang = cb_data.split(":")[-1]
            await svc.record_consent(telegram_user_id=user_id, language=lang)
            action_taken = f"consent_granted_{lang}"
        elif cb_data.startswith("action:"):
            parts = cb_data.split(":")
            action_name = parts[1] if len(parts) > 1 else "unknown"
            await svc.handle_driver_action(telegram_user_id=user_id, action=action_name)
            action_taken = f"driver_action_{action_name}"

    return WebhookResponse(ok=True, duplicate=False, action_taken=action_taken)


# ── 2. Dispatcher Driver Channels & Deep-link Tokens (Protected) ───────────────


@router.post("/drivers/{driver_id}/link-token", response_model=LinkTokenResponse)
async def generate_driver_link_token(
    driver_id: uuid.UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[TelegramDriverService, Depends(_tg_service)],
) -> LinkTokenResponse:
    """Generates an expiring, single-use onboarding deep-link for a fleet driver."""
    raw_token, deep_link = await svc.create_link_token(
        organization_id=user.org_id,
        driver_id=driver_id,
        expires_hours=48,
    )
    expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=48)
    return LinkTokenResponse(
        driver_id=driver_id,
        raw_token=raw_token,
        deep_link=deep_link,
        expires_at=expires_at,
    )


@router.get("/drivers/{driver_id}/channel", response_model=DriverChannelResponse)
async def get_driver_channel(
    driver_id: uuid.UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> DriverChannelResponse:
    """Retrieves authenticated Telegram driver channel details and status."""
    stmt = select(DriverChannel).where(
        DriverChannel.organization_id == user.org_id,
        DriverChannel.driver_id == driver_id,
        DriverChannel.deleted_at.is_(None),
    )
    res = await db.execute(stmt)
    channel = res.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver channel not linked")
    return channel


@router.post("/drivers/{driver_id}/channel/unlink", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_driver_channel(
    driver_id: uuid.UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    svc: Annotated[TelegramDriverService, Depends(_tg_service)],
) -> None:
    """Unlinks a driver from Telegram and revokes access."""
    stmt = select(DriverChannel).where(
        DriverChannel.organization_id == user.org_id,
        DriverChannel.driver_id == driver_id,
        DriverChannel.deleted_at.is_(None),
    )
    res = await db.execute(stmt)
    channel = res.scalar_one_or_none()
    if channel:
        await svc.revoke_consent(telegram_user_id=channel.telegram_user_id, purge_location=True)
