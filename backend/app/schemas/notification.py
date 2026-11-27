"""Pydantic schemas for Notification Center."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NotificationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    recipient_user_id: uuid.UUID
    event_type: str
    severity: str
    title: str
    body: str
    payload: dict[str, Any]
    channels: list[str]
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationItem]
    total: int
    unread_count: int


class UnreadCountResponse(BaseModel):
    unread_count: int


class MarkReadRequest(BaseModel):
    notification_ids: list[uuid.UUID] = Field(default_factory=list)


class NotificationPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: uuid.UUID
    organization_id: uuid.UUID
    quiet_hours_enabled: bool
    quiet_hours_start: str
    quiet_hours_end: str
    timezone: str
    digest_mode: bool
    telegram_chat_id: str | None = None
    channel_preferences: dict[str, Any] = Field(default_factory=dict)
    snoozed_until: datetime | None = None


class NotificationPreferenceUpdate(BaseModel):
    quiet_hours_enabled: bool | None = None
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    timezone: str | None = None
    digest_mode: bool | None = None
    telegram_chat_id: str | None = None
    channel_preferences: dict[str, Any] | None = None
    snooze_minutes: int | None = None


class NotificationDeliveryLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    notification_id: uuid.UUID
    channel: str
    status: str
    attempts: int
    last_error: str | None = None
    sent_at: datetime | None = None
    created_at: datetime
