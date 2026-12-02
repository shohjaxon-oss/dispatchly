"""Unit tests for Step 08.8: Public API Scope Matrix, API Key Security, SSRF Defense, Webhooks, and Export/Import."""

from __future__ import annotations

import json
import time
import uuid
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.api.v1.public_api import PUBLIC_ROUTE_SCOPE_MATRIX
from app.main import app
from app.models.domain import Broker, Load
from app.models.public_api import TenantApiKey, WebhookEndpoint
from app.schemas.errors import (
    ForbiddenError,
    RateLimitError,
    UnauthorizedError,
    ValidationError,
)
from app.schemas.public_api import (
    ApiKeyCreateRequest,
    ExportRequest,
    ImportRequest,
    WebhookEndpointCreate,
)
from app.services.public_api.service import (
    MAX_WEBHOOK_CONSECUTIVE_FAILURES,
    PublicApiService,
    hash_api_key,
    sign_webhook_payload,
    verify_webhook_signature,
)
from app.services.public_api.ssrf import validate_webhook_url_ssrf
from app.core.security import encrypt_field


def _make_async_db() -> AsyncMock:
    db = AsyncMock()
    db.added: list[object] = []

    def _add(obj: object) -> None:
        if getattr(obj, "id", None) is None and hasattr(obj, "id"):
            obj.id = uuid.uuid4()
        db.added.append(obj)

    db.add = MagicMock(side_effect=_add)
    db.flush = AsyncMock()
    return db


def test_public_api_scope_matrix_covers_100_percent_of_public_routes() -> None:
    """Every `/v1/public/*` route in OpenAPI schema must appear in PUBLIC_ROUTE_SCOPE_MATRIX."""
    openapi = app.openapi()
    discovered: set[str] = set()
    for path, ops in openapi["paths"].items():
        if path.startswith("/v1/public/"):
            for method in ops:
                if method.lower() in ("get", "post", "put", "patch", "delete"):
                    discovered.add(f"{method.upper()}:{path}")

    assert len(discovered) >= 4
    assert discovered == set(PUBLIC_ROUTE_SCOPE_MATRIX.keys())


@pytest.mark.asyncio
async def test_api_key_hashing_scope_enforcement_rotation_and_no_secret_leak() -> None:
    """API keys store only SHA-256 hash, enforce scopes & rate limits, rotate cleanly, and never leak raw secrets in audit logs."""
    org_id = uuid.uuid4()
    db = _make_async_db()
    db.scalar = AsyncMock(return_value=None)

    svc = PublicApiService(db=db, organization_id=org_id)
    key_row, raw_key = await svc.create_api_key(
        ApiKeyCreateRequest(
            name="TMS Sync",
            scopes=["loads:read"],
            rate_limit_per_min=2,
        ),
        actor_email="admin@dispatchly.local",
    )

    assert raw_key.startswith("dsp_live_")
    assert key_row.key_hash == hash_api_key(raw_key)
    assert key_row.key_hash != raw_key
    # Verify raw key NEVER appears in audit payload
    audit_payloads = [
        json.dumps(obj.payload)
        for obj in db.added
        if getattr(obj, "__tablename__", "") == "audit_log"
    ]
    assert all(raw_key not in p for p in audit_payloads)

    # Authenticate valid scope
    db.scalar = AsyncMock(return_value=key_row)
    authed = await PublicApiService.authenticate_raw_key(db, raw_key, "loads:read")
    assert authed.id == key_row.id

    # Missing scope -> ForbiddenError
    with pytest.raises(ForbiddenError, match="lacks required scope"):
        await PublicApiService.authenticate_raw_key(db, raw_key, "loads:write")

    # Exceeding per-key rate limit (2/min) -> RateLimitError
    with pytest.raises(RateLimitError):
        await PublicApiService.authenticate_raw_key(db, raw_key, "loads:read")

    # Rotate revokes old key and mints new one
    db.get = AsyncMock(return_value=key_row)
    db.scalar = AsyncMock(return_value=None)
    new_row, new_raw = await svc.rotate_api_key(key_row.id)
    assert key_row.revoked_at is not None
    assert new_raw != raw_key

    # Revoked old key rejected
    db.scalar = AsyncMock(return_value=key_row)
    with pytest.raises(UnauthorizedError, match="revoked"):
        await PublicApiService.authenticate_raw_key(db, raw_key, "loads:read")


def test_webhook_ssrf_defense_blocks_private_loopback_and_dns_rebinding() -> None:
    """SSRF validator blocks http, localhost, metadata, private IPs, and DNS rebinding into RFC1918/loopback."""
    blocked_urls = [
        "http://hooks.example.com/webhook",
        "https://localhost/hook",
        "https://127.0.0.1/hook",
        "https://10.0.0.5/hook",
        "https://172.16.0.10/hook",
        "https://192.168.1.50/hook",
        "https://169.254.169.254/latest/meta-data/",
        "https://[::1]/hook",
        "https://user:pass@hooks.example.com/hook",
        "https://internal.service.local/hook",
    ]
    for url in blocked_urls:
        with pytest.raises(ValidationError):
            validate_webhook_url_ssrf(url)

    # DNS rebinding simulation: public hostname resolving to internal 10.x IP must be blocked
    with pytest.raises(ValidationError, match="restricted IP"):
        validate_webhook_url_ssrf(
            "https://rebind.attacker.example/hook",
            resolver=lambda _host: ["10.20.30.40"],
        )

    # Public global IP succeeds
    ips = validate_webhook_url_ssrf(
        "https://hooks.example.com/webhook",
        resolver=lambda _host: ["93.184.216.34"],
    )
    assert ips == ["93.184.216.34"]


@pytest.mark.asyncio
async def test_webhook_hmac_signing_replay_tolerance_and_auto_disable() -> None:
    """Webhooks verify HMAC signatures with replay protection and auto-disable after 5 failures."""
    secret = "whsec_test_secret_123456"
    payload = '{"event_type":"load.created"}'
    now = int(time.time())
    hdr = sign_webhook_payload(secret, now, payload)

    assert verify_webhook_signature(secret, hdr, payload, now_ts=now) is True
    assert verify_webhook_signature(secret, hdr, '{"tampered":1}', now_ts=now) is False
    assert verify_webhook_signature(secret, hdr, payload, now_ts=now + 600) is False  # expired replay

    # Delivery failure auto-disable at 5 consecutive errors
    org_id = uuid.uuid4()
    ep = WebhookEndpoint(
        id=uuid.uuid4(),
        organization_id=org_id,
        url="https://hooks.example.com/events",
        secret_encrypted=encrypt_field(secret),
        events=["load.created"],
        is_active=True,
        consecutive_failures=MAX_WEBHOOK_CONSECUTIVE_FAILURES - 1,
    )

    failing_transport = httpx.MockTransport(lambda req: httpx.Response(500, text="Down"))
    async with httpx.AsyncClient(transport=failing_transport) as mock_client:
        db = _make_async_db()
        res_empty = MagicMock()
        res_empty.first.return_value = None
        res_empty.all.return_value = []
        db.scalars = AsyncMock(return_value=res_empty)

        svc = PublicApiService(db=db, organization_id=org_id)
        log = await svc.dispatch_webhook_event(
            endpoint=ep,
            event_type="load.created",
            payload={"load_id": "123"},
            http_client=mock_client,
            resolver=lambda _h: ["93.184.216.34"],
            attempt=5,
        )

    assert log.status == "dead_letter"
    assert ep.is_active is False
    assert ep.consecutive_failures == MAX_WEBHOOK_CONSECUTIVE_FAILURES


@pytest.mark.asyncio
async def test_export_and_csv_import_dry_run() -> None:
    """CSV/JSON export audits access; CSV import dry-run validates rows without persisting."""
    org_id = uuid.uuid4()
    broker = Broker(id=uuid.uuid4(), organization_id=org_id, name="Echo Global", mc_number="MC-123")

    db = _make_async_db()
    res_brokers = MagicMock()
    res_brokers.all.return_value = [broker]
    db.scalars = AsyncMock(return_value=res_brokers)
    db.scalar = AsyncMock(return_value=None)

    svc = PublicApiService(db=db, organization_id=org_id)
    exp = await svc.export_data(ExportRequest(entity="brokers", format="csv"))
    assert exp.row_count == 1
    assert exp.content is not None
    assert "Echo Global" in exp.content

    imp = await svc.import_csv(
        ImportRequest(
            entity="brokers",
            csv_content="name,mc_number\nArrive Logistics,MC-777\n,MC-BAD\n",
            dry_run=True,
        )
    )
    assert imp.dry_run is True
    assert imp.total_rows == 2
    assert imp.valid_rows == 1
    assert imp.created_rows == 0
    assert len(imp.errors) == 1
    assert imp.errors[0].row_number == 2
