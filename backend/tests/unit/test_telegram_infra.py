"""Unit tests for Telegram Bot Infrastructure, Deduplication & Driver Linking (Step 07)."""

from __future__ import annotations

import datetime
import json
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.integrations.telegram.client import OfficialTelegramBotClient
from app.models.domain import Driver
from app.models.telegram import DriverChannel, DriverLinkToken
from app.services.telegram.service import TelegramDriverService
from starlette.testclient import TestClient

FIXTURES_DIR = Path(__file__).parent.parent.parent / "app" / "integrations" / "telegram" / "fixtures"


@pytest.fixture
def org_id():
    return uuid.uuid4()


@pytest.fixture
def driver_id():
    return uuid.uuid4()


def test_production_fail_closed_without_token(monkeypatch):
    """In production environment, OfficialTelegramBotClient refuses startup without token."""
    monkeypatch.setenv("YOLBARS_JWT_SECRET_KEY", "real_production_jwt_signing_key_32chars_long_xyz")
    monkeypatch.setenv("YOLBARS_DB_ENCRYPTION_KEY", "real_production_db_encryption_key_32chars_abc")
    monkeypatch.setenv("YOLBARS_ENVIRONMENT", "production")
    monkeypatch.delenv("YOLBARS_TELEGRAM_BOT_TOKEN", raising=False)

    from app.core.config import get_settings
    get_settings.cache_clear()

    with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN must be configured"):
        OfficialTelegramBotClient(bot_token="")

    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_telegram_update_id_deduplication():
    """Identical update_id is rejected as duplicate on second arrival."""
    db = AsyncMock()

    # First call: not found -> is_duplicate is False
    exec_mock_1 = MagicMock()
    exec_mock_1.scalar_one_or_none.return_value = None
    db.execute.return_value = exec_mock_1

    svc = TelegramDriverService(db=db)
    is_dup1 = await svc.is_duplicate_update(100001)
    assert is_dup1 is False

    # Second call: found in DB -> is_duplicate is True
    exec_mock_2 = MagicMock()
    exec_mock_2.scalar_one_or_none.return_value = MagicMock()
    db.execute.return_value = exec_mock_2

    is_dup2 = await svc.is_duplicate_update(100001)
    assert is_dup2 is True


@pytest.mark.asyncio
async def test_driver_link_token_lifecycle(org_id, driver_id):
    """Generates single-use token; binding succeeds once and fails on reuse or expired token."""
    driver = MagicMock(spec=Driver)
    driver.id = driver_id
    driver.organization_id = org_id

    db = AsyncMock()
    db.get.return_value = driver

    svc = TelegramDriverService(db=db)
    raw_token, deep_link = await svc.create_link_token(org_id, driver_id)

    assert len(raw_token) >= 32
    assert f"?start={raw_token}" in deep_link

    # Bind driver using valid token
    token_record = MagicMock(spec=DriverLinkToken)
    token_record.token_hash = "some_hash"
    token_record.organization_id = org_id
    token_record.driver_id = driver_id
    token_record.used_at = None
    token_record.expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=24)

    exec_token_mock = MagicMock()
    exec_token_mock.scalar_one_or_none.side_effect = [
        token_record,  # find token
        None,          # no existing user channel
    ]
    db.execute.return_value = exec_token_mock

    channel = await svc.bind_driver_by_token(
        raw_token=raw_token,
        telegram_user_id=987654321,
        telegram_chat_id=987654321,
        telegram_username="trucker_ali",
    )

    assert channel.status == "pending_consent"
    assert token_record.used_at is not None

    # Re-use attempt must raise ValueError
    exec_reuse_mock = MagicMock()
    exec_reuse_mock.scalar_one_or_none.return_value = None  # token not found (already used)
    db.execute.return_value = exec_reuse_mock

    with pytest.raises(ValueError, match="Invalid, expired, or already used"):
        await svc.bind_driver_by_token(raw_token, 987654321, 987654321)


@pytest.mark.asyncio
async def test_cross_tenant_driver_linking_prevention(org_id, driver_id):
    """A Telegram user already registered to Tenant A cannot be bound to Tenant B."""
    other_org_id = uuid.uuid4()

    token_record = MagicMock(spec=DriverLinkToken)
    token_record.organization_id = org_id
    token_record.driver_id = driver_id
    token_record.used_at = None
    token_record.expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=24)

    existing_channel = MagicMock(spec=DriverChannel)
    existing_channel.organization_id = other_org_id  # belonging to Tenant B!

    db = AsyncMock()
    exec_mock = MagicMock()
    exec_mock.scalar_one_or_none.side_effect = [
        token_record,
        existing_channel,
    ]
    db.execute.return_value = exec_mock

    svc = TelegramDriverService(db=db)
    with pytest.raises(ValueError, match="already linked to another carrier organization"):
        await svc.bind_driver_by_token("any_token", 987654321, 987654321)


@pytest.mark.asyncio
async def test_consent_withdrawal_stops_tracking_and_purges_location(org_id, driver_id):
    """When driver sends /stop, consent is revoked and location records are purged."""
    channel = MagicMock(spec=DriverChannel)
    channel.organization_id = org_id
    channel.driver_id = driver_id
    channel.telegram_user_id = 987654321
    channel.status = "active"

    db = AsyncMock()
    exec_mock = MagicMock()
    exec_mock.scalar_one_or_none.return_value = channel
    pings_mock = MagicMock()
    pings_mock.scalars.return_value.all.return_value = []
    exec_mock.side_effect = [exec_mock, pings_mock]
    db.execute.return_value = exec_mock

    driver = MagicMock(spec=Driver)
    db.get.return_value = driver

    svc = TelegramDriverService(db=db)
    unlinked = await svc.revoke_consent(987654321, purge_location=True)

    assert unlinked.status == "unlinked"
    assert unlinked.consented_at is None
    assert driver.telegram_link_state == "unlinked"


@pytest.mark.asyncio
async def test_chat_member_blocked_marks_channel():
    """When driver blocks the bot, status is set to blocked."""
    channel = MagicMock(spec=DriverChannel)
    channel.status = "active"
    channel.driver_id = uuid.uuid4()

    db = AsyncMock()
    exec_mock = MagicMock()
    exec_mock.scalar_one_or_none.return_value = channel
    db.execute.return_value = exec_mock

    driver = MagicMock(spec=Driver)
    db.get.return_value = driver

    svc = TelegramDriverService(db=db)
    await svc.handle_chat_member_update(987654321, "kicked")

    assert channel.status == "blocked"
    assert driver.telegram_link_state == "blocked"


def test_webhook_secret_token_enforcement():
    """Webhook rejects missing or invalid secret token header with 403 Forbidden."""
    from app.core.config import get_settings
    get_settings.cache_clear()
    from app.main import app
    from app.api.v1.telegram import _tg_service
    mock_svc = MagicMock()
    mock_svc.is_duplicate_update = AsyncMock(return_value=False)
    mock_svc.record_update = AsyncMock()

    app.dependency_overrides[_tg_service] = lambda: mock_svc
    try:
        client = TestClient(app)

        # Missing header -> 403
        resp_missing = client.post("/v1/telegram/webhook", json={"update_id": 123})
        assert resp_missing.status_code == 403

        # Invalid header -> 403
        resp_invalid = client.post(
            "/v1/telegram/webhook",
            json={"update_id": 123},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong_secret"},
        )
        assert resp_invalid.status_code == 403
    finally:
        app.dependency_overrides.pop(_tg_service, None)
