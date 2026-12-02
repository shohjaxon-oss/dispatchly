"""Notification Service — Centralized event dispatch, deduplication, preferences, and delivery logging."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.models.auth import Membership
from app.models.notification import (
    Notification,
    NotificationDeliveryLog,
    NotificationPreference,
)
from app.services.notification.catalog import (
    EventSpec,
    generate_dedupe_key,
    get_event_spec,
)
from app.services.outbox_service import OutboxService
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

MAX_NOTIFICATIONS_PER_HOUR = 60
SENSITIVE_KEYS = {
    "password",
    "secret",
    "token",
    "api_key",
    "ssn",
    "tax_id",
    "routing_number",
    "account_number",
}


def sanitize_notification_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Strip or redact sensitive fields to prevent PII / credential leaks."""
    sanitized: dict[str, Any] = {}
    for k, v in payload.items():
        if k.lower() in SENSITIVE_KEYS:
            sanitized[k] = "[REDACTED]"
        elif isinstance(v, dict):
            sanitized[k] = sanitize_notification_payload(v)
        elif k.lower() in ("phone", "driver_phone") and isinstance(v, str) and len(v) >= 4:
            # Mask phone number, e.g. +1***1234
            sanitized[k] = f"***-{v[-4:]}"
        else:
            sanitized[k] = v
    return sanitized


def is_in_quiet_hours(dt: datetime, pref: NotificationPreference) -> bool:
    """Check if the given datetime falls within user's configured quiet hours."""
    if not pref.quiet_hours_enabled:
        return False

    try:
        user_tz = ZoneInfo(pref.timezone)
    except (ZoneInfoNotFoundError, Exception):
        user_tz = ZoneInfo("UTC")

    local_dt = dt.astimezone(user_tz)
    current_time = local_dt.time()

    try:
        start_h, start_m = map(int, pref.quiet_hours_start.split(":"))
        end_h, end_m = map(int, pref.quiet_hours_end.split(":"))
    except ValueError:
        return False

    from datetime import time

    start_time = time(start_h, start_m)
    end_time = time(end_h, end_m)

    if start_time <= end_time:
        return start_time <= current_time <= end_time
    else:  # Overnight span, e.g. 22:00 to 07:00
        return current_time >= start_time or current_time <= end_time


class NotificationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.outbox_service = OutboxService(db)

    async def get_or_create_preference(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> NotificationPreference:
        """Retrieve existing preference or create tenant default."""
        stmt = select(NotificationPreference).where(
            NotificationPreference.user_id == user_id,
            NotificationPreference.organization_id == organization_id,
        )
        res = await self.db.scalars(stmt)
        pref = res.first()
        if not pref:
            pref = NotificationPreference(
                user_id=user_id,
                organization_id=organization_id,
                quiet_hours_enabled=False,
                quiet_hours_start="22:00",
                quiet_hours_end="07:00",
                timezone="UTC",
                digest_mode=False,
                channel_preferences={},
            )
            self.db.add(pref)
            await self.db.flush()
        return pref

    async def update_preference(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        *,
        quiet_hours_enabled: bool | None = None,
        quiet_hours_start: str | None = None,
        quiet_hours_end: str | None = None,
        timezone: str | None = None,
        digest_mode: bool | None = None,
        telegram_chat_id: str | None = None,
        channel_preferences: dict[str, Any] | None = None,
        snooze_minutes: int | None = None,
    ) -> NotificationPreference:
        """Update user preferences for notification channels and schedules."""
        pref = await self.get_or_create_preference(user_id, organization_id)
        if quiet_hours_enabled is not None:
            pref.quiet_hours_enabled = quiet_hours_enabled
        if quiet_hours_start is not None:
            pref.quiet_hours_start = quiet_hours_start
        if quiet_hours_end is not None:
            pref.quiet_hours_end = quiet_hours_end
        if timezone is not None:
            pref.timezone = timezone
        if digest_mode is not None:
            pref.digest_mode = digest_mode
        if telegram_chat_id is not None:
            pref.telegram_chat_id = telegram_chat_id
        if channel_preferences is not None:
            # merge with existing preferences
            curr = dict(pref.channel_preferences or {})
            curr.update(channel_preferences)
            pref.channel_preferences = curr
        if snooze_minutes is not None:
            if snooze_minutes > 0:
                pref.snoozed_until = datetime.now(UTC) + timedelta(minutes=snooze_minutes)
            else:
                pref.snoozed_until = None

        await self.db.flush()
        return pref

    async def resolve_recipients(
        self,
        organization_id: uuid.UUID,
        recipients_rule: str,
    ) -> list[uuid.UUID]:
        """Resolve tenant user IDs matching the catalog recipient rule (e.g. role:dispatcher)."""
        roles: list[str] = []
        for part in recipients_rule.split(","):
            part = part.strip()
            if part.startswith("role:"):
                role_name = part.replace("role:", "")
                if role_name == "all":
                    roles.clear()
                    break
                roles.append(role_name)

        stmt = select(Membership.user_id).where(Membership.organization_id == organization_id)
        if roles:
            stmt = stmt.where(Membership.role.in_(roles))

        res = await self.db.scalars(stmt)
        return list(set(res.all()))

    async def emit_event(
        self,
        *,
        event_type: str,
        organization_id: uuid.UUID,
        title: str,
        body: str,
        payload: dict[str, Any] | None = None,
        resource_id: str | None = None,
        state: str | None = None,
        custom_recipient_ids: list[uuid.UUID] | None = None,
    ) -> list[Notification]:
        """Process event, apply deduplication, preferences, rate limits, and dispatch channels."""
        spec: EventSpec = get_event_spec(event_type)
        dedupe_key = generate_dedupe_key(event_type, organization_id, resource_id, state)
        now = datetime.now(UTC)

        # Deduplication check: check if identical dedupe_key was emitted recently
        cutoff = now - timedelta(seconds=spec.dedupe_window_seconds)
        dedupe_stmt = select(Notification).where(
            Notification.organization_id == organization_id,
            Notification.dedupe_key == dedupe_key,
            Notification.created_at >= cutoff,
        )
        existing = await self.db.scalars(dedupe_stmt)
        if existing.first():
            logger.info("Notification deduplicated for key=%s", dedupe_key)
            return []

        # Resolve recipients
        if custom_recipient_ids:
            recipient_ids = custom_recipient_ids
        else:
            recipient_ids = await self.resolve_recipients(organization_id, spec.recipients_rule)

        if not recipient_ids:
            return []

        sanitized_payload = sanitize_notification_payload(payload or {})
        created_notifications: list[Notification] = []

        for user_id in recipient_ids:
            pref = await self.get_or_create_preference(user_id, organization_id)

            # Check snooze
            if pref.snoozed_until and pref.snoozed_until > now:
                # Snoozed for this user
                continue

            # Check rate cap (max 60 notifications per recipient per hour)
            one_hour_ago = now - timedelta(hours=1)
            count_stmt = select(func.count(Notification.id)).where(
                Notification.recipient_user_id == user_id,
                Notification.created_at >= one_hour_ago,
            )
            recent_count = await self.db.scalar(count_stmt) or 0
            if recent_count >= MAX_NOTIFICATIONS_PER_HOUR:
                logger.warning("Recipient %s reached notification rate cap (%d/hr)", user_id, recent_count)
                # We can suppress or log rate cap
                continue

            # Determine active channels for this user & event
            user_event_prefs = (pref.channel_preferences or {}).get(event_type, {})

            in_quiet = is_in_quiet_hours(now, pref)

            notif = Notification(
                organization_id=organization_id,
                recipient_user_id=user_id,
                event_type=event_type,
                severity=spec.severity,
                title=title,
                body=body,
                payload=sanitized_payload,
                dedupe_key=dedupe_key,
                channels=list(spec.default_channels),
                is_read=False,
            )
            self.db.add(notif)
            await self.db.flush()
            created_notifications.append(notif)

            for channel in spec.default_channels:
                # 1. Check user preference opt-out
                if user_event_prefs.get(channel) is False:
                    self.db.add(
                        NotificationDeliveryLog(
                            organization_id=organization_id,
                            notification_id=notif.id,
                            channel=channel,
                            status="suppressed_preference",
                            attempts=0,
                        )
                    )
                    continue

                # 2. Quiet hours check (only applies if not bypass_quiet_hours and channel is external)
                if in_quiet and not spec.bypass_quiet_hours and channel in ("email", "telegram"):
                    self.db.add(
                        NotificationDeliveryLog(
                            organization_id=organization_id,
                            notification_id=notif.id,
                            channel=channel,
                            status="suppressed_quiet_hours",
                            attempts=0,
                        )
                    )
                    continue

                # 3. Digest mode check (applies if user has digest_mode and event doesn't bypass digest)
                if pref.digest_mode and not spec.bypass_digest and channel in ("email", "telegram"):
                    self.db.add(
                        NotificationDeliveryLog(
                            organization_id=organization_id,
                            notification_id=notif.id,
                            channel=channel,
                            status="suppressed_digest",
                            attempts=0,
                        )
                    )
                    continue

                # 4. Dispatch channel
                if channel == "in_app":
                    self.db.add(
                        NotificationDeliveryLog(
                            organization_id=organization_id,
                            notification_id=notif.id,
                            channel=channel,
                            status="sent",
                            attempts=1,
                            sent_at=now,
                        )
                    )
                else:
                    # External channel -> deliver via Transactional Outbox
                    self.db.add(
                        NotificationDeliveryLog(
                            organization_id=organization_id,
                            notification_id=notif.id,
                            channel=channel,
                            status="queued",
                            attempts=0,
                        )
                    )
                    await self.outbox_service.record_event(
                        aggregate_type="notification",
                        aggregate_id=str(notif.id),
                        event_type=f"notification.{channel}.dispatch",
                        payload={
                            "notification_id": str(notif.id),
                            "recipient_user_id": str(user_id),
                            "channel": channel,
                            "title": title,
                            "body": body,
                            "severity": spec.severity,
                            "event_type": event_type,
                        },
                        organization_id=organization_id,
                    )

        await self.db.flush()
        return created_notifications

    async def list_notifications(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        *,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Notification], int, int]:
        """Fetch notifications for user within tenant, along with total and unread count."""
        base_where = [
            Notification.recipient_user_id == user_id,
            Notification.organization_id == organization_id,
        ]

        # Total unread count
        unread_stmt = select(func.count(Notification.id)).where(
            *base_where,
            Notification.is_read.is_(False),
        )
        unread_count = await self.db.scalar(unread_stmt) or 0

        # Query items
        query_where = list(base_where)
        if unread_only:
            query_where.append(Notification.is_read.is_(False))

        total_stmt = select(func.count(Notification.id)).where(*query_where)
        total = await self.db.scalar(total_stmt) or 0

        items_stmt = (
            select(Notification)
            .where(*query_where)
            .order_by(Notification.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        res = await self.db.scalars(items_stmt)
        return list(res.all()), total, unread_count

    async def mark_as_read(
        self,
        notification_ids: list[uuid.UUID],
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> int:
        """Mark specific notifications as read."""
        if not notification_ids:
            return 0
        stmt = (
            update(Notification)
            .where(
                Notification.id.in_(notification_ids),
                Notification.recipient_user_id == user_id,
                Notification.organization_id == organization_id,
            )
            .values(is_read=True, read_at=datetime.now(UTC))
        )
        res = await self.db.execute(stmt)
        await self.db.flush()
        return int(getattr(res, "rowcount", 0) or 0)

    async def mark_all_as_read(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> int:
        """Mark all unread notifications for the user as read."""
        stmt = (
            update(Notification)
            .where(
                Notification.recipient_user_id == user_id,
                Notification.organization_id == organization_id,
                Notification.is_read.is_(False),
            )
            .values(is_read=True, read_at=datetime.now(UTC))
        )
        res = await self.db.execute(stmt)
        await self.db.flush()
        return int(getattr(res, "rowcount", 0) or 0)

    async def get_unread_count(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> int:
        """Return the unread notification count."""
        stmt = select(func.count(Notification.id)).where(
            Notification.recipient_user_id == user_id,
            Notification.organization_id == organization_id,
            Notification.is_read.is_(False),
        )
        return await self.db.scalar(stmt) or 0

    async def get_delivery_logs(
        self,
        organization_id: uuid.UUID,
        limit: int = 50,
    ) -> list[NotificationDeliveryLog]:
        """Admin delivery log retrieval."""
        stmt = (
            select(NotificationDeliveryLog)
            .where(NotificationDeliveryLog.organization_id == organization_id)
            .order_by(NotificationDeliveryLog.created_at.desc())
            .limit(limit)
        )
        res = await self.db.scalars(stmt)
        return list(res.all())
