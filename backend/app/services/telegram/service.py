"""Telegram Driver Bot Service (Step 07).

Orchestrates multi-tenant driver onboarding, consent verification, live status callbacks,
geofenced location tracking, problem reporting, and document intake.
"""

from __future__ import annotations

import datetime
import hashlib
import secrets
import uuid
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.telegram.client import (
    MockTelegramBotClient,
    TelegramBlockedError,
    TelegramBotClient,
    TelegramChatNotFoundError,
)
from app.models.domain import Driver, Load, LoadAssignment, LoadEvent, LoadStop
from app.models.telegram import (
    DriverChannel,
    DriverLinkToken,
    DriverLocationPing,
    TelegramUpdateLog,
)
from app.services.routing.service import RoutingService, haversine_miles

# Geofence detection threshold: 0.5 miles (~800 meters) around stop coordinates
GEOFENCE_RADIUS_MILES = 0.5


class TelegramDriverService:
    """Core domain logic for Telegram driver communications."""

    def __init__(
        self,
        db: AsyncSession,
        bot_client: TelegramBotClient | None = None,
        routing_service: RoutingService | None = None,
    ) -> None:
        self.db = db
        self.bot_client = bot_client or MockTelegramBotClient()
        self.routing_service = routing_service or RoutingService()

    # ── 1. Update Ingestion & Deduplication ──────────────────────────────────

    async def is_duplicate_update(self, update_id: int) -> bool:
        stmt = select(TelegramUpdateLog).where(TelegramUpdateLog.update_id == update_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none() is not None

    async def record_update(
        self,
        update_id: int,
        update_type: str,
        user_id: int | None = None,
        chat_id: int | None = None,
    ) -> TelegramUpdateLog:
        chat_hash = hashlib.sha256(str(chat_id).encode()).hexdigest() if chat_id else None
        log_entry = TelegramUpdateLog(
            update_id=update_id,
            update_type=update_type,
            telegram_user_id=user_id,
            chat_id_hash=chat_hash,
            is_processed=True,
        )
        self.db.add(log_entry)
        await self.db.flush()
        return log_entry

    # ── 2. Driver Linking & Deep Links ───────────────────────────────────────

    async def create_link_token(
        self,
        organization_id: uuid.UUID,
        driver_id: uuid.UUID,
        expires_hours: int = 48,
    ) -> tuple[str, str]:
        """Generates single-use 48h token hashed-at-rest. Returns (raw_token, deep_link_url)."""
        driver = await self.db.get(Driver, driver_id)
        if not driver or driver.organization_id != organization_id:
            raise ValueError("Driver not found in organization")

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=expires_hours)

        token_record = DriverLinkToken(
            organization_id=organization_id,
            driver_id=driver_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.db.add(token_record)
        await self.db.commit()

        bot_username = getattr(get_settings(), "telegram_bot_username", "yolbars_dispatch_bot")
        deep_link = f"https://t.me/{bot_username}?start={raw_token}"
        return raw_token, deep_link

    async def bind_driver_by_token(
        self,
        raw_token: str,
        telegram_user_id: int,
        telegram_chat_id: int,
        telegram_username: str | None = None,
    ) -> DriverChannel:
        """Validates token and binds telegram user to that driver only. Fails on reuse/cross-tenant."""
        token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
        now = datetime.datetime.now(datetime.timezone.utc)

        stmt = select(DriverLinkToken).where(
            DriverLinkToken.token_hash == token_hash,
            DriverLinkToken.used_at.is_(None),
            DriverLinkToken.expires_at > now,
        )
        res = await self.db.execute(stmt)
        token_record = res.scalar_one_or_none()

        if not token_record:
            raise ValueError("Invalid, expired, or already used linking token")

        # Check if this telegram_user_id is already bound to another tenant
        existing_user_stmt = select(DriverChannel).where(
            DriverChannel.telegram_user_id == telegram_user_id,
            DriverChannel.deleted_at.is_(None),
        )
        existing_user_res = await self.db.execute(existing_user_stmt)
        existing_channel = existing_user_res.scalar_one_or_none()

        if existing_channel and existing_channel.organization_id != token_record.organization_id:
            raise ValueError("Telegram user is already linked to another carrier organization")

        # Mark token as used
        token_record.used_at = now

        # Create or update DriverChannel
        if existing_channel:
            channel = existing_channel
            channel.driver_id = token_record.driver_id
            channel.telegram_chat_id = telegram_chat_id
            channel.telegram_username = telegram_username
            channel.status = "pending_consent"
            channel.last_active_at = now
        else:
            channel = DriverChannel(
                organization_id=token_record.organization_id,
                driver_id=token_record.driver_id,
                telegram_user_id=telegram_user_id,
                telegram_chat_id=telegram_chat_id,
                telegram_username=telegram_username,
                language="uz",
                status="pending_consent",
                last_active_at=now,
            )
            self.db.add(channel)

        # Update Driver model status
        driver = await self.db.get(Driver, token_record.driver_id)
        if driver:
            driver.telegram_chat_id = str(telegram_chat_id)
            driver.telegram_link_state = "pending_consent"

        await self.db.commit()
        return channel

    # ── 3. Consent Management ────────────────────────────────────────────────

    async def record_consent(
        self,
        telegram_user_id: int,
        language: str = "uz",
        version: str = "1.0",
    ) -> DriverChannel:
        """Records explicit driver consent with timestamp and version."""
        stmt = select(DriverChannel).where(
            DriverChannel.telegram_user_id == telegram_user_id,
            DriverChannel.deleted_at.is_(None),
        )
        res = await self.db.execute(stmt)
        channel = res.scalar_one_or_none()
        if not channel:
            raise ValueError("Driver channel not found")

        now = datetime.datetime.now(datetime.timezone.utc)
        channel.language = language
        channel.consent_version = version
        channel.consented_at = now
        channel.status = "active"
        channel.last_active_at = now

        driver = await self.db.get(Driver, channel.driver_id)
        if driver:
            driver.language = language
            driver.telegram_link_state = "active"

        await self.db.commit()
        return channel

    async def revoke_consent(self, telegram_user_id: int, purge_location: bool = True) -> DriverChannel:
        """Withdraws consent, stops processing, and purges location history."""
        stmt = select(DriverChannel).where(
            DriverChannel.telegram_user_id == telegram_user_id,
            DriverChannel.deleted_at.is_(None),
        )
        res = await self.db.execute(stmt)
        channel = res.scalar_one_or_none()
        if not channel:
            raise ValueError("Driver channel not found")

        channel.status = "unlinked"
        channel.consented_at = None
        channel.last_location_lat = None
        channel.last_location_lon = None
        channel.last_location_at = None

        driver = await self.db.get(Driver, channel.driver_id)
        if driver:
            driver.telegram_chat_id = None
            driver.telegram_link_state = "unlinked"

        if purge_location:
            # Purge driver location pings per privacy policy
            pings_stmt = select(DriverLocationPing).where(
                DriverLocationPing.driver_id == channel.driver_id,
            )
            pings_res = await self.db.execute(pings_stmt)
            for p in pings_res.scalars().all():
                await self.db.delete(p)

        await self.db.commit()
        return channel

    # ── 4. Active Load & Status Action Callbacks ──────────────────────────────

    async def get_active_load_for_driver(self, driver_id: uuid.UUID) -> Load | None:
        """Finds currently active load assigned to driver."""
        active_statuses = ("assigned", "picked_up", "in_transit")
        stmt = (
            select(Load)
            .join(LoadAssignment, Load.id == LoadAssignment.load_id)
            .where(
                LoadAssignment.driver_id == driver_id,
                LoadAssignment.is_active.is_(True),
                Load.status.in_(active_statuses),
                Load.deleted_at.is_(None),
            )
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def handle_driver_action(
        self,
        telegram_user_id: int,
        action: str,  # arrived_pickup, loaded, departed_pickup, arrived_delivery, delivered, problem
        note: str | None = None,
    ) -> dict[str, Any]:
        """Handles inline button action press from driver. Emits load_event (driver_update)."""
        stmt = select(DriverChannel).where(
            DriverChannel.telegram_user_id == telegram_user_id,
            DriverChannel.deleted_at.is_(None),
        )
        res = await self.db.execute(stmt)
        channel = res.scalar_one_or_none()
        if not channel or channel.status != "active":
            raise ValueError("Active driver channel required")

        load = await self.get_active_load_for_driver(channel.driver_id)
        now = datetime.datetime.now(datetime.timezone.utc)

        action_names = {
            "arrived_pickup": "Driver arrived at pickup",
            "loaded": "Driver confirmed cargo loaded",
            "departed_pickup": "Driver departed pickup stop",
            "arrived_delivery": "Driver arrived at delivery stop",
            "delivered": "Driver delivered shipment",
            "problem": f"Driver reported issue: {note or 'Unspecified'}",
        }
        event_text = action_names.get(action, f"Driver action: {action}")

        if load:
            event = LoadEvent(
                organization_id=channel.organization_id,
                load_id=load.id,
                event_type="note",
                text=event_text,
                actor_email=f"driver:{channel.driver_id}",
                payload={"source": "driver_telegram", "action": action},
                occurred_at=now,
            )
            self.db.add(event)
            await self.db.commit()

        return {
            "action": action,
            "recorded_at": now.isoformat(),
            "load_id": str(load.id) if load else None,
            "event_text": event_text,
        }

    # ── 5. Location Handling & Geofencing ────────────────────────────────────

    async def handle_location_ping(
        self,
        telegram_user_id: int,
        latitude: float,
        longitude: float,
        accuracy_m: float | None = None,
        is_live: bool = False,
    ) -> dict[str, Any]:
        """Records location ping while load is active, tests geofence proximity."""
        stmt = select(DriverChannel).where(
            DriverChannel.telegram_user_id == telegram_user_id,
            DriverChannel.deleted_at.is_(None),
        )
        res = await self.db.execute(stmt)
        channel = res.scalar_one_or_none()
        if not channel or channel.status != "active":
            raise ValueError("Active driver channel required")

        now = datetime.datetime.now(datetime.timezone.utc)
        channel.last_location_lat = latitude
        channel.last_location_lon = longitude
        channel.last_location_at = now
        channel.last_active_at = now

        load = await self.get_active_load_for_driver(channel.driver_id)
        ping = DriverLocationPing(
            organization_id=channel.organization_id,
            driver_id=channel.driver_id,
            load_id=load.id if load else None,
            latitude=latitude,
            longitude=longitude,
            accuracy_m=accuracy_m,
            is_live=is_live,
            recorded_at=now,
        )
        self.db.add(ping)

        # Geofence check against stops
        geofence_event = None
        if load and load.stops:
            for stop in load.stops:
                stop_coords = self.routing_service.resolve_city_coords(stop.city, stop.state)
                if stop_coords:
                    dist = haversine_miles((latitude, longitude), stop_coords)
                    if dist <= GEOFENCE_RADIUS_MILES:
                        geofence_event = f"SUGGESTED: Driver within {dist:.1f}mi of {stop.stop_type} stop ({stop.city}, {stop.state})"
                        event = LoadEvent(
                            organization_id=channel.organization_id,
                            load_id=load.id,
                            event_type="note",
                            text=geofence_event,
                            actor_email="geofence_engine",
                            payload={"source": "geofence_engine", "proximity_miles": dist},
                            occurred_at=now,
                        )
                        self.db.add(event)
                        break

        await self.db.commit()
        return {
            "recorded": True,
            "latitude": latitude,
            "longitude": longitude,
            "geofence_event": geofence_event,
        }

    # ── 6. Handling Bot Blocked / Unblocked ───────────────────────────────────

    async def handle_chat_member_update(
        self,
        telegram_user_id: int,
        new_status: str,  # kicked, member, left
    ) -> None:
        stmt = select(DriverChannel).where(
            DriverChannel.telegram_user_id == telegram_user_id,
            DriverChannel.deleted_at.is_(None),
        )
        res = await self.db.execute(stmt)
        channel = res.scalar_one_or_none()
        if not channel:
            return

        if new_status == "kicked":
            channel.status = "blocked"
            driver = await self.db.get(Driver, channel.driver_id)
            if driver:
                driver.telegram_link_state = "blocked"
        elif new_status == "member" and channel.status == "blocked":
            channel.status = "active"
            driver = await self.db.get(Driver, channel.driver_id)
            if driver:
                driver.telegram_link_state = "active"

        await self.db.commit()
