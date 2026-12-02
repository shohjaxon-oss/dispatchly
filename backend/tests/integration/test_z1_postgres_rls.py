"""Z1 real PostgreSQL 16 RLS, immutable audit_log, Redis, and PyJWT integration tests."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
import redis.asyncio as aioredis
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.middleware import RedisIdempotencyStore, RedisRateLimiter
from app.core.security import (
    compute_audit_hash,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.db.session import set_rls_org_id

APP_PG_URL = os.getenv(
    "YOLBARS_APP_TEST_DATABASE_URL",
    "postgresql+asyncpg://yolbars_app:yolbars_pass@127.0.0.1:5433/yolbars",
)
OWNER_PG_URL = os.getenv(
    "YOLBARS_DATABASE_URL",
    "postgresql+asyncpg://yolbars_owner:owner_password_change_in_prod@127.0.0.1:5433/yolbars",
)


@pytest.mark.asyncio
async def test_postgres_rls_enforced_for_non_superuser_and_audit_immutable() -> None:
    """Verify non-superuser yolbars_app cannot bypass RLS and audit_log is append-only."""
    owner_engine = create_async_engine(OWNER_PG_URL, echo=False)
    app_engine = create_async_engine(APP_PG_URL, echo=False)
    owner_maker = async_sessionmaker(owner_engine, class_=AsyncSession, expire_on_commit=False)
    app_maker = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)

    org_a = uuid.uuid4()
    org_b = uuid.uuid4()
    carrier_a = uuid.uuid4()
    audit_id = uuid.uuid4()

    try:
        # 1. Seed two organizations as owner (organization itself is not tenant-scoped).
        async with owner_maker() as s:
            await s.execute(
                text(
                    "INSERT INTO organization (id, name, slug, plan, is_active) "
                    "VALUES (:id, :name, :slug, 'pro', true)"
                ),
                {"id": org_a, "name": "Org Alpha", "slug": f"alpha-{org_a.hex[:8]}"},
            )
            await s.execute(
                text(
                    "INSERT INTO organization (id, name, slug, plan, is_active) "
                    "VALUES (:id, :name, :slug, 'pro', true)"
                ),
                {"id": org_b, "name": "Org Beta", "slug": f"beta-{org_b.hex[:8]}"},
            )
            await s.commit()

        # 2. As non-superuser yolbars_app WITH app.org_id = org_a: insert carrier_client.
        async with app_maker() as s:
            await set_rls_org_id(s, org_a)
            await s.execute(
                text(
                    "INSERT INTO carrier_client "
                    "(id, organization_id, legal_name, payment_terms, status, version) "
                    "VALUES (:id, :org_id, 'Alpha Freight LLC', 'net_30', 'active', 1)"
                ),
                {"id": carrier_a, "org_id": org_a},
            )
            await s.commit()

        # 3. Without app.org_id set: SELECT returns 0 rows and INSERT fails RLS WITH CHECK.
        async with app_maker() as s:
            res = await s.execute(
                text("SELECT id FROM carrier_client WHERE id = :id"),
                {"id": carrier_a},
            )
            assert res.fetchall() == []

            with pytest.raises(DBAPIError):
                await s.execute(
                    text(
                        "INSERT INTO carrier_client "
                        "(id, organization_id, legal_name, payment_terms, status, version) "
                        "VALUES (:id, :org_id, 'Unauth Freight', 'net_30', 'active', 1)"
                    ),
                    {"id": uuid.uuid4(), "org_id": org_a},
                )
            await s.rollback()

        # 4. With app.org_id = org_b: Org A's carrier is invisible and cannot be updated.
        async with app_maker() as s:
            await set_rls_org_id(s, org_b)
            res = await s.execute(
                text("SELECT id FROM carrier_client WHERE id = :id"),
                {"id": carrier_a},
            )
            assert res.fetchall() == []

            upd = await s.execute(
                text("UPDATE carrier_client SET legal_name = 'Hijacked' WHERE id = :id"),
                {"id": carrier_a},
            )
            assert upd.rowcount == 0
            await s.rollback()

        # 5. Audit log: INSERT succeeds with org_a, UPDATE & DELETE are blocked by trigger.
        import json

        entry_hash = compute_audit_hash(
            None,
            json.dumps(
                {
                    "organization_id": str(org_a),
                    "action": "test.create",
                    "entity_type": "carrier_client",
                    "entity_id": str(carrier_a),
                },
                sort_keys=True,
            ).encode(),
        )
        async with app_maker() as s:
            await set_rls_org_id(s, org_a)
            await s.execute(
                text(
                    "INSERT INTO audit_log "
                    "(id, organization_id, action, resource_type, resource_id, payload, entry_hash, created_at) "
                    "VALUES (:id, :org_id, 'test.create', 'carrier_client', :eid, '{}'::jsonb, :hash, :ts)"
                ),
                {
                    "id": audit_id,
                    "org_id": org_a,
                    "eid": str(carrier_a),
                    "hash": entry_hash,
                    "ts": datetime.now(UTC),
                },
            )
            await s.commit()

        async with app_maker() as s:
            await set_rls_org_id(s, org_a)
            with pytest.raises(DBAPIError, match="audit_log is immutable"):
                await s.execute(
                    text("UPDATE audit_log SET action = 'tampered' WHERE id = :id"),
                    {"id": audit_id},
                )
            await s.rollback()

        async with app_maker() as s:
            await set_rls_org_id(s, org_a)
            with pytest.raises(DBAPIError, match="audit_log is immutable"):
                await s.execute(
                    text("DELETE FROM audit_log WHERE id = :id"),
                    {"id": audit_id},
                )
            await s.rollback()
    finally:
        # Clean up test rows via owner (disable trigger temporarily? audit_log is immutable; keep or clean carrier/org)
        async with owner_maker() as s:
            await s.execute(
                text("DELETE FROM carrier_client WHERE organization_id = :org_id"),
                {"org_id": org_a},
            )
            await s.execute(
                text("DELETE FROM organization WHERE id = :id"),
                {"id": org_b},
            )
            await s.commit()
        await owner_engine.dispose()
        await app_engine.dispose()


@pytest.mark.asyncio
async def test_redis_rate_limiter_and_idempotency_shared_across_instances() -> None:
    """Verify two separate RedisRateLimiter/RedisIdempotencyStore instances share Redis state."""
    settings = get_settings()
    client = aioredis.from_url(settings.redis_url, encoding="utf-8", decode_responses=True)
    try:
        await client.ping()
    except Exception as exc:
        await client.aclose()
        pytest.skip(f"Redis unavailable at {settings.redis_url}: {exc}")

    try:
        key = f"z1-test-ip-{uuid.uuid4().hex}"
        limiter_a = RedisRateLimiter(requests_per_minute=2, burst=0, redis_client=client)
        limiter_b = RedisRateLimiter(requests_per_minute=2, burst=0, redis_client=client)

        ok1, _ = await limiter_a.is_allowed(key)
        ok2, _ = await limiter_b.is_allowed(key)
        ok3, retry_after = await limiter_a.is_allowed(key)
        assert ok1 is True
        assert ok2 is True
        assert ok3 is False
        assert retry_after >= 1

        idem_a = RedisIdempotencyStore(ttl_seconds=60, redis_client=client)
        idem_b = RedisIdempotencyStore(ttl_seconds=60, redis_client=client)
        idem_key = f"idem-{uuid.uuid4().hex}"
        await idem_a.set(idem_key, "hash123", 201, b'{"ok":true}', {"Content-Type": "application/json"})
        cached = await idem_b.get(idem_key)
        assert cached is not None
        assert cached[0] == "hash123"
        assert cached[1] == 201
        assert cached[2] == b'{"ok":true}'
    finally:
        await client.aclose()


def test_pyjwt_access_and_refresh_tokens_roundtrip() -> None:
    """Verify PyJWT HS256 access/refresh token creation, jti presence, and tamper rejection."""
    import jwt

    uid = str(uuid.uuid4())
    org_id = str(uuid.uuid4())
    access = create_access_token(uid, org_id=org_id, role="admin", mfa_level=1)
    refresh = create_refresh_token(uid, org_id=org_id)

    a_payload = decode_token(access)
    r_payload = decode_token(refresh)
    assert a_payload["sub"] == uid
    assert a_payload["org"] == org_id
    assert a_payload["type"] == "access"
    assert r_payload["type"] == "refresh"
    assert "jti" in r_payload and len(r_payload["jti"]) > 8

    tampered = access[:-4] + "XXXX"
    with pytest.raises(jwt.PyJWTError):
        decode_token(tampered)
