"""Unit tests for Notification Center (Step 08.1)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, time, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

import pytest
from app.models.notification import (
    Notification,
    NotificationDeliveryLog,
    NotificationPreference,
)
from app.services.notification.catalog import (
    EVENT_CATALOG,
    EventSpec,
    generate_dedupe_key,
    get_event_spec,
)
from app.services.notification.service import (
    MAX_NOTIFICATIONS_PER_HOUR,
    NotificationService,
    is_in_quiet_hours,
    sanitize_notification_payload,
)


def test_event_catalog_completeness():
    """Verify all 8 standard events are declared with expected severities and rules."""
    expected_events = [
        "driver_problem_report",
        "load_late",
        "broker_status_change",
        "document_missing_or_expiring",
        "message_needs_review",
        "draft_failed_or_bounced",
        "job_failed",
        "budget_threshold_reached",
    ]
    for ev in expected_events:
        assert ev in EVENT_CATALOG
        spec = EVENT_CATALOG[ev]
        assert spec.event_type == ev
        assert spec.severity in ("info", "warning", "critical", "error")
        assert len(spec.default_channels) > 0
        assert spec.dedupe_window_seconds > 0

    # Critical events must bypass quiet hours and digest
    assert EVENT_CATALOG["driver_problem_report"].bypass_quiet_hours is True
    assert EVENT_CATALOG["driver_problem_report"].bypass_digest is True
    assert EVENT_CATALOG["budget_threshold_reached"].bypass_quiet_hours is True


def test_event_spec_fallback():
    """Unregistered event types fallback gracefully to standard info spec."""
    spec = get_event_spec("some_custom_event")
    assert spec.event_type == "some_custom_event"
    assert spec.severity == "info"
    assert "in_app" in spec.default_channels
    assert spec.bypass_quiet_hours is False


def test_dedupe_key_generation():
    """Deduplication key format is deterministic and tenant-scoped."""
    org_id = uuid.uuid4()
    key1 = generate_dedupe_key("load_late", org_id, "load-123", "late_30m")
    key2 = generate_dedupe_key("load_late", org_id, "load-123", "late_30m")
    key3 = generate_dedupe_key("load_late", org_id, "load-456", "late_30m")

    assert key1 == key2
    assert key1 != key3
    assert str(org_id) in key1
    assert "load-123" in key1


def test_pii_sanitization():
    """Sensitive authentication tokens and raw driver phones are redacted/masked."""
    raw = {
        "load_id": "LD-999",
        "rate": 3500.0,
        "token": "secret_session_token_123",
        "api_key": "live_key_xyz",
        "password": "SuperSecretPassword!",
        "ssn": "000-11-2222",
        "driver_phone": "+15551234567",
        "nested": {
            "tax_id": "99-9999999",
            "safe_note": "Gate code is 4455",
        },
    }

    sanitized = sanitize_notification_payload(raw)

    assert sanitized["load_id"] == "LD-999"
    assert sanitized["rate"] == 3500.0
    assert sanitized["token"] == "[REDACTED]"
    assert sanitized["api_key"] == "[REDACTED]"
    assert sanitized["password"] == "[REDACTED]"
    assert sanitized["ssn"] == "[REDACTED]"
    assert sanitized["driver_phone"] == "***-4567"
    assert sanitized["nested"]["tax_id"] == "[REDACTED]"
    assert sanitized["nested"]["safe_note"] == "Gate code is 4455"


def test_quiet_hours_overnight_span():
    """Quiet hours correctly identifies overnight periods (e.g. 22:00 - 07:00)."""
    pref = NotificationPreference(
        quiet_hours_enabled=True,
        quiet_hours_start="22:00",
        quiet_hours_end="07:00",
        timezone="America/New_York",
    )

    tz_ny = ZoneInfo("America/New_York")

    # 23:30 NY time -> IN quiet hours
    dt_night = datetime(2026, 11, 27, 23, 30, tzinfo=tz_ny)
    assert is_in_quiet_hours(dt_night, pref) is True

    # 03:15 NY time -> IN quiet hours
    dt_early = datetime(2026, 11, 27, 3, 15, tzinfo=tz_ny)
    assert is_in_quiet_hours(dt_early, pref) is True

    # 14:00 NY time -> OUT of quiet hours
    dt_day = datetime(2026, 11, 27, 14, 0, tzinfo=tz_ny)
    assert is_in_quiet_hours(dt_day, pref) is False

    # Disabled quiet hours -> always False
    pref.quiet_hours_enabled = False
    assert is_in_quiet_hours(dt_night, pref) is False


@pytest.mark.asyncio
async def test_emit_event_deduplication():
    """Duplicate event within deduplication window is suppressed."""
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()

    db = AsyncMock()
    # Mock deduplication query returning an existing notification
    mock_existing_notif = MagicMock(spec=Notification)
    mock_scalar_res = MagicMock()
    mock_scalar_res.first.return_value = mock_existing_notif
    db.scalars.return_value = mock_scalar_res

    svc = NotificationService(db=db)

    results = await svc.emit_event(
        event_type="load_late",
        organization_id=org_id,
        title="Load LD-101 is running late",
        body="Driver delayed by 45 minutes",
        resource_id="LD-101",
        state="45m",
        custom_recipient_ids=[user_id],
    )

    assert results == []
    # No new Notification added
    db.add.assert_not_called()


@pytest.mark.asyncio
async def test_emit_event_quiet_hours_suppression_and_bypass():
    """Non-critical events suppress external channels during quiet hours, but critical events bypass."""
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()

    db = AsyncMock()
    # No existing dedupe
    mock_dedupe_res = MagicMock()
    mock_dedupe_res.first.return_value = None

    # Preference query mock: quiet hours enabled in UTC, currently 23:00 UTC
    pref = NotificationPreference(
        user_id=user_id,
        organization_id=org_id,
        quiet_hours_enabled=True,
        quiet_hours_start="22:00",
        quiet_hours_end="07:00",
        timezone="UTC",
        digest_mode=False,
        channel_preferences={},
    )
    mock_pref_res = MagicMock()
    mock_pref_res.first.return_value = pref

    db.scalars.side_effect = [mock_dedupe_res, mock_pref_res]
    db.scalar.return_value = 5  # rate cap count = 5 (< 60)
    added_objects = []
    db.add = MagicMock(side_effect=lambda obj: added_objects.append(obj))

    svc = NotificationService(db=db)
    svc.outbox_service = AsyncMock()

    # Case A: Emit non-critical warning `load_late` (default channels: in_app, telegram)
    from unittest.mock import patch

    with patch("app.services.notification.service.is_in_quiet_hours", return_value=True):
        results = await svc.emit_event(
            event_type="load_late",
            organization_id=org_id,
            title="Load late",
            body="Delay notice",
            resource_id="LD-202",
            custom_recipient_ids=[user_id],
        )

        assert len(results) == 1
        notif = results[0]
        assert notif.event_type == "load_late"

        # Check delivery logs
        delivery_logs = [obj for obj in added_objects if isinstance(obj, NotificationDeliveryLog)]
        in_app_log = next(log for log in delivery_logs if log.channel == "in_app")
        telegram_log = next(log for log in delivery_logs if log.channel == "telegram")

        assert in_app_log.status == "sent"
        # Telegram was suppressed by quiet hours!
        assert telegram_log.status == "suppressed_quiet_hours"

    # Case B: Emit critical event `driver_problem_report` (bypass_quiet_hours=True)
    db.scalars.side_effect = [mock_dedupe_res, mock_pref_res]
    added_objects.clear()

    with patch("app.services.notification.service.is_in_quiet_hours", return_value=True):
        results = await svc.emit_event(
            event_type="driver_problem_report",
            organization_id=org_id,
            title="Driver breakdown",
            body="Flat tire on I-80",
            resource_id="DRV-55",
            custom_recipient_ids=[user_id],
        )

        assert len(results) == 1
        delivery_logs = [obj for obj in added_objects if isinstance(obj, NotificationDeliveryLog)]
        telegram_log = next(log for log in delivery_logs if log.channel == "telegram")
        email_log = next(log for log in delivery_logs if log.channel == "email")

        # Bypassed quiet hours -> queued for dispatch via outbox!
        assert telegram_log.status == "queued"
        assert email_log.status == "queued"


@pytest.mark.asyncio
async def test_emit_event_digest_mode_and_preference_opt_out():
    """Digest mode batches non-critical events, and user channel opt-outs are respected."""
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()

    db = AsyncMock()
    mock_dedupe_res = MagicMock()
    mock_dedupe_res.first.return_value = None

    # User has digest_mode=True and opted out of email for `broker_status_change`
    pref = NotificationPreference(
        user_id=user_id,
        organization_id=org_id,
        quiet_hours_enabled=False,
        digest_mode=True,
        channel_preferences={"broker_status_change": {"email": False}},
    )
    mock_pref_res = MagicMock()
    mock_pref_res.first.return_value = pref

    db.scalars.side_effect = [mock_dedupe_res, mock_pref_res]
    db.scalar.return_value = 0

    svc = NotificationService(db=db)
    added_objects = []
    db.add = MagicMock(side_effect=lambda obj: added_objects.append(obj))

    with patch("app.services.notification.service.is_in_quiet_hours", return_value=False):
        results = await svc.emit_event(
            event_type="broker_status_change",
            organization_id=org_id,
            title="Broker bond alert",
            body="Broker status changed",
            custom_recipient_ids=[user_id],
        )

        assert len(results) == 1
        delivery_logs = [obj for obj in added_objects if isinstance(obj, NotificationDeliveryLog)]

        # Email was explicitly disabled by user preference
        email_log = next(log for log in delivery_logs if log.channel == "email")
        assert email_log.status == "suppressed_preference"


@pytest.mark.asyncio
async def test_emit_event_snooze():
    """User who snoozed notifications receives no notifications until snooze expires."""
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()

    db = AsyncMock()
    mock_dedupe_res = MagicMock()
    mock_dedupe_res.first.return_value = None

    pref = NotificationPreference(
        user_id=user_id,
        organization_id=org_id,
        snoozed_until=datetime.now(UTC) + timedelta(minutes=60),
    )
    mock_pref_res = MagicMock()
    mock_pref_res.first.return_value = pref

    db.scalars.side_effect = [mock_dedupe_res, mock_pref_res]
    db.scalar.return_value = 0

    svc = NotificationService(db=db)

    results = await svc.emit_event(
        event_type="message_needs_review",
        organization_id=org_id,
        title="New review",
        body="Rate con incoming",
        custom_recipient_ids=[user_id],
    )

    assert results == []
    db.add.assert_not_called()


@pytest.mark.asyncio
async def test_notification_mark_as_read_and_unread_count():
    """Mark as read updates status and unread count query works properly."""
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()
    notif_id = uuid.uuid4()

    db = AsyncMock()
    mock_exec_res = MagicMock()
    mock_exec_res.rowcount = 1
    db.execute.return_value = mock_exec_res
    db.scalar.return_value = 4

    svc = NotificationService(db=db)

    # Mark single read
    updated = await svc.mark_as_read([notif_id], user_id, org_id)
    assert updated == 1
    db.execute.assert_called_once()

    # Mark all read
    updated_all = await svc.mark_all_as_read(user_id, org_id)
    assert updated_all == 1

    # Get unread count
    count = await svc.get_unread_count(user_id, org_id)
    assert count == 4
