"""Unit tests for platform layer: Request-Id, Idempotency, Rate Limiting, RFC 9457."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from app.core.middleware import InMemoryRateLimiter
from app.db.session import get_session
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def test_client() -> TestClient:
    app = create_app()

    async def mock_get_session() -> AsyncMock:
        yield AsyncMock()

    app.dependency_overrides[get_session] = mock_get_session
    return TestClient(app)


def test_request_id_generated_when_missing(test_client: TestClient) -> None:
    resp = test_client.get("/v1/health")
    assert resp.status_code == 200
    assert "x-request-id" in resp.headers
    assert len(resp.headers["x-request-id"]) > 10


def test_request_id_propagated_when_supplied(test_client: TestClient) -> None:
    custom_id = "custom-req-id-123456"
    resp = test_client.get("/v1/health", headers={"X-Request-Id": custom_id})
    assert resp.status_code == 200
    assert resp.headers["x-request-id"] == custom_id


def test_rfc9457_validation_error_format(test_client: TestClient) -> None:
    """Invalid payload must return RFC 9457 application/problem+json with status 422."""
    resp = test_client.post(
        "/v1/auth/register",
        json={"email": "not-an-email", "password": "weak"},  # Invalid schema
    )
    assert resp.status_code == 422
    assert "application/problem+json" in resp.headers["content-type"]
    body = resp.json()
    assert body["status"] == 422
    assert body["title"] == "Validation Error"
    assert "type" in body
    assert "extensions" in body
    assert "errors" in body["extensions"]


def test_idempotency_invalid_key_format(test_client: TestClient) -> None:
    """Invalid idempotency key length/characters must return 422."""
    resp = test_client.post(
        "/v1/auth/register",
        json={},
        headers={"X-Idempotency-Key": "short"},  # < 16 chars
    )
    assert resp.status_code == 422
    assert "application/problem+json" in resp.headers["content-type"]
    body = resp.json()
    assert body["title"] == "Invalid Idempotency Key"


def test_rate_limiter_token_bucket() -> None:
    """Token bucket must reject requests after capacity is exhausted."""
    limiter = InMemoryRateLimiter(requests_per_minute=2, burst=0)  # total 2 tokens
    client = "test-client-1"

    allowed1, _ = limiter.is_allowed(client)
    allowed2, _ = limiter.is_allowed(client)
    allowed3, wait = limiter.is_allowed(client)

    assert allowed1 is True
    assert allowed2 is True
    assert allowed3 is False
    assert wait >= 1
