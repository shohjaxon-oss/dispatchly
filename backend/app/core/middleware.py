"""Platform HTTP middlewares — Request ID, Redis-backed Idempotency, and Redis Rate Limiting."""

from __future__ import annotations

import base64
import hashlib
import json
import time
import uuid
from collections import defaultdict
from collections.abc import AsyncGenerator, Callable
from typing import Any, cast

import redis.asyncio as aioredis
import structlog
from fastapi import Request, Response
from fastapi.responses import ORJSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import get_settings
from app.core.security import is_valid_idempotency_key
from app.schemas.errors import ProblemDetail

logger = structlog.get_logger(__name__)

_redis_client: aioredis.Redis | None = None


def _get_redis() -> aioredis.Redis | None:
    """Return shared async Redis client configured from settings.redis_url."""
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = aioredis.from_url(  # type: ignore[no-untyped-call]
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=0.3,
            socket_timeout=0.5,
        )
    return _redis_client


# ── 1. Request ID Middleware ──────────────────────────────────────────────────


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Propagates or generates an X-Request-Id and attaches it to logs and headers."""

    async def dispatch(self, request: Request, call_next: Callable[..., Any]) -> Response:
        request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        response = await call_next(request)
        response.headers["X-Request-Id"] = request_id
        return cast(Response, response)


# ── 2. Redis Rate Limiting (with non-prod fallback for unit TestClient) ───────


class InMemoryRateLimiter:
    """Fallback local sliding-window rate limiter used only if Redis is offline in dev/test."""

    def __init__(self, requests_per_minute: int = 120, burst: int = 20) -> None:
        self.capacity = requests_per_minute + burst
        self.rate = requests_per_minute / 60.0
        self.buckets: dict[str, tuple[float, float]] = defaultdict(
            lambda: (float(self.capacity), time.time()),
        )

    def is_allowed(self, client_key: str) -> tuple[bool, int]:
        now = time.time()
        tokens, last_update = self.buckets[client_key]
        elapsed = now - last_update
        tokens = min(float(self.capacity), tokens + elapsed * self.rate)

        if tokens >= 1.0:
            self.buckets[client_key] = (tokens - 1.0, now)
            return True, int(tokens - 1.0)
        self.buckets[client_key] = (tokens, now)
        retry_after = int(max(1, (1.0 - tokens) / self.rate))
        return False, retry_after


class RedisRateLimiter:
    """Distributed fixed-minute Redis rate limiter shared across all API workers."""

    def __init__(
        self,
        requests_per_minute: int = 300,
        burst: int = 50,
        redis_client: aioredis.Redis | None = None,
    ) -> None:
        self.limit = requests_per_minute + burst
        self.redis = redis_client
        self._fallback = InMemoryRateLimiter(requests_per_minute=requests_per_minute, burst=burst)

    async def is_allowed(self, client_key: str) -> tuple[bool, int]:
        client = self.redis or _get_redis()
        if client is not None:
            try:
                minute_slot = int(time.time() // 60)
                key = f"dispatchly:rl:{client_key}:{minute_slot}"
                count = await client.incr(key)
                if count == 1:
                    await client.expire(key, 65)
                if count <= self.limit:
                    return True, max(0, self.limit - count)
                ttl = await client.ttl(key)
                return False, max(1, int(ttl if ttl and ttl > 0 else 60))
            except Exception as exc:
                if get_settings().environment == "production":
                    logger.error("redis_rate_limit_error", error=str(exc))
                    return False, 5
        return self._fallback.is_allowed(client_key)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Enforces rate limits via Redis, returning RFC 9457 429 on exhaustion."""

    def __init__(
        self,
        app: ASGIApp,
        limiter: RedisRateLimiter | InMemoryRateLimiter | None = None,
    ) -> None:
        super().__init__(app)
        self.limiter: RedisRateLimiter | InMemoryRateLimiter = limiter or RedisRateLimiter(
            requests_per_minute=300, burst=50
        )

    async def dispatch(self, request: Request, call_next: Callable[..., Any]) -> Response:
        if request.url.path in ("/v1/health", "/v1/ready"):
            return cast(Response, await call_next(request))

        client_ip = request.client.host if request.client else "127.0.0.1"
        if isinstance(self.limiter, RedisRateLimiter):
            allowed, wait_or_remaining = await self.limiter.is_allowed(client_ip)
        else:
            allowed, wait_or_remaining = self.limiter.is_allowed(client_ip)

        if not allowed:
            problem = ProblemDetail(
                type="https://dispatchly.app/errors/rate-limit",
                title="Too Many Requests",
                status=429,
                detail=f"Rate limit exceeded. Try again in {wait_or_remaining} seconds.",
                instance=str(request.url),
            )
            return ORJSONResponse(
                content=problem.model_dump(exclude_none=True),
                status_code=429,
                headers={
                    "Content-Type": "application/problem+json",
                    "Retry-After": str(wait_or_remaining),
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Remaining"] = str(wait_or_remaining)
        return cast(Response, response)


# ── 3. Redis Idempotency Middleware ───────────────────────────────────────────


class InMemoryIdempotencyStore:
    """Fallback local idempotency cache used only if Redis is offline in unit tests."""

    def __init__(self) -> None:
        self.store: dict[str, tuple[str, int, bytes, dict[str, str]]] = {}

    def get(self, key: str) -> tuple[str, int, bytes, dict[str, str]] | None:
        return self.store.get(key)

    def set(
        self,
        key: str,
        request_hash: str,
        status_code: int,
        body: bytes,
        headers: dict[str, str],
    ) -> None:
        self.store[key] = (request_hash, status_code, body, headers)


class RedisIdempotencyStore:
    """Distributed Redis idempotency cache (24h TTL) shared across API workers."""

    def __init__(
        self,
        ttl_seconds: int = 86400,
        redis_client: aioredis.Redis | None = None,
    ) -> None:
        self.ttl_seconds = ttl_seconds
        self.redis = redis_client
        self._fallback = InMemoryIdempotencyStore()

    async def get(self, key: str) -> tuple[str, int, bytes, dict[str, str]] | None:
        client = self.redis or _get_redis()
        if client is not None:
            try:
                raw = await client.get(f"dispatchly:idem:{key}")
                if raw:
                    obj = json.loads(raw)
                    return (
                        obj["req_hash"],
                        int(obj["status"]),
                        base64.b64decode(obj["body_b64"]),
                        dict(obj["headers"]),
                    )
                return None
            except Exception:
                pass
        return self._fallback.get(key)

    async def set(
        self,
        key: str,
        request_hash: str,
        status_code: int,
        body: bytes,
        headers: dict[str, str],
    ) -> None:
        client = self.redis or _get_redis()
        if client is not None:
            try:
                payload = json.dumps(
                    {
                        "req_hash": request_hash,
                        "status": status_code,
                        "body_b64": base64.b64encode(body).decode("ascii"),
                        "headers": headers,
                    }
                )
                await client.setex(f"dispatchly:idem:{key}", self.ttl_seconds, payload)
                return
            except Exception:
                pass
        self._fallback.set(key, request_hash, status_code, body, headers)


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Caches mutative responses using X-Idempotency-Key in Redis."""

    def __init__(
        self,
        app: ASGIApp,
        store: RedisIdempotencyStore | InMemoryIdempotencyStore | None = None,
    ) -> None:
        super().__init__(app)
        self.store: RedisIdempotencyStore | InMemoryIdempotencyStore = (
            store or RedisIdempotencyStore()
        )

    async def dispatch(self, request: Request, call_next: Callable[..., Any]) -> Response:
        if request.method not in ("POST", "PUT", "PATCH"):
            return cast(Response, await call_next(request))

        idempotency_key = request.headers.get("X-Idempotency-Key")
        if not idempotency_key:
            return cast(Response, await call_next(request))

        if not is_valid_idempotency_key(idempotency_key):
            problem = ProblemDetail(
                type="https://dispatchly.app/errors/validation",
                title="Invalid Idempotency Key",
                status=422,
                detail="X-Idempotency-Key must be 16 to 128 URL-safe characters.",
                instance=str(request.url),
            )
            return ORJSONResponse(
                content=problem.model_dump(exclude_none=True),
                status_code=422,
                headers={"Content-Type": "application/problem+json"},
            )

        body_bytes = await request.body()
        req_hash = hashlib.sha256(body_bytes).hexdigest()

        if isinstance(self.store, RedisIdempotencyStore):
            cached = await self.store.get(idempotency_key)
        else:
            cached = self.store.get(idempotency_key)

        if cached:
            cached_hash, status_code, cached_body, cached_headers = cached
            if cached_hash != req_hash:
                problem = ProblemDetail(
                    type="https://dispatchly.app/errors/idempotency-conflict",
                    title="Idempotency Conflict",
                    status=409,
                    detail="X-Idempotency-Key was already used with a different request payload.",
                    instance=str(request.url),
                )
                return ORJSONResponse(
                    content=problem.model_dump(exclude_none=True),
                    status_code=409,
                    headers={"Content-Type": "application/problem+json"},
                )

            resp_headers = dict(cached_headers)
            resp_headers["X-Cache-Lookup"] = "HIT-IDEMPOTENT"
            return Response(
                content=cached_body,
                status_code=status_code,
                headers=resp_headers,
                media_type="application/json",
            )

        response = await call_next(request)

        if response.status_code < 500:
            resp_body = [section async for section in response.body_iterator]
            response.body_iterator = _iterate_in_chunks(resp_body)
            full_body = b"".join(resp_body)
            if isinstance(self.store, RedisIdempotencyStore):
                await self.store.set(
                    idempotency_key,
                    req_hash,
                    response.status_code,
                    full_body,
                    dict(response.headers),
                )
            else:
                self.store.set(
                    idempotency_key,
                    req_hash,
                    response.status_code,
                    full_body,
                    dict(response.headers),
                )

        return cast(Response, response)


async def _iterate_in_chunks(chunks: list[bytes]) -> AsyncGenerator[bytes, None]:
    for chunk in chunks:
        yield chunk
