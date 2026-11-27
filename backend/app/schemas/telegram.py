"""Pydantic schemas for Telegram Bot & Driver Channels (Step 07)."""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LinkTokenResponse(BaseModel):
    driver_id: uuid.UUID
    raw_token: str
    deep_link: str
    expires_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class DriverChannelResponse(BaseModel):
    id: uuid.UUID
    driver_id: uuid.UUID
    telegram_user_id: int
    telegram_username: str | None = None
    language: str
    status: str
    consent_version: str | None = None
    consented_at: datetime.datetime | None = None
    last_location_lat: float | None = None
    last_location_lon: float | None = None
    last_location_at: datetime.datetime | None = None
    last_active_at: datetime.datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class WebhookResponse(BaseModel):
    ok: bool = True
    duplicate: bool = False
    action_taken: str | None = None
