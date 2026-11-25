"""Platform HTTP middlewares — Request ID, Idempotency, and Rate Limiting."""

from __future__ import annotations

import hashlib
import time
import uuid
from collections import defaultdict
from collections.abc import AsyncGenerator, Callable
from typing import Any, cast

import structlog
from fastapi import Request, Response
from fastapi.responses import ORJSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.security import is_valid_idempotency_key
from app.schemas.errors import ProblemDetail

logger = structlog.get_logger(__name__)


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


# ── 2. In-Memory Rate Limiting (Token Bucket / Sliding Window) ────────────────


class InMemoryRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self, requests_per_minute: int = 120, burst: int = 20) -> None:
        self.capacity = requests_per_minute + burst
        self.rate = requests_per_minute / 60.0  # tokens per second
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
        else:
            self.buckets[client_key] = (tokens, now)
            retry_after = int(max(1, (1.0 - tokens) / self.rate))
            return False, retry_after


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Enforces rate limits, returning RFC 9457 429 on exhaustion."""

    def __init__(self, app: ASGIApp, limiter: InMemoryRateLimiter | None = None) -> None:
        super().__init__(app)
        self.limiter = limiter or InMemoryRateLimiter(requests_per_minute=300, burst=50)

    async def dispatch(self, request: Request, call_next: Callable[..., Any]) -> Response:
        # Skip health endpoints from rate limiting
        if request.url.path in ("/v1/health", "/v1/ready"):
            return cast(Response, await call_next(request))

        client_ip = request.client.host if request.client else "127.0.0.1"
        allowed, wait_or_remaining = self.limiter.is_allowed(client_ip)

        if not allowed:
            problem = ProblemDetail(
                type="https://yolbars.app/errors/rate-limit",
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


# ── 3. Idempotency Middleware ─────────────────────────────────────────────────


class InMemoryIdempotencyStore:
    """Caches idempotent responses for repeated requests."""

    def __init__(self) -> None:
        # key -> (request_hash, status_code, body_bytes, headers_dict)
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


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Caches mutative responses using X-Idempotency-Key."""

    def __init__(self, app: ASGIApp, store: InMemoryIdempotencyStore | None = None) -> None:
        super().__init__(app)
        self.store = store or InMemoryIdempotencyStore()

    async def dispatch(self, request: Request, call_next: Callable[..., Any]) -> Response:
        if request.method not in ("POST", "PUT", "PATCH"):
            return cast(Response, await call_next(request))

        idempotency_key = request.headers.get("X-Idempotency-Key")
        if not idempotency_key:
            return cast(Response, await call_next(request))

        # Validate key format
        if not is_valid_idempotency_key(idempotency_key):
            problem = ProblemDetail(
                type="https://yolbars.app/errors/validation",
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

        # Read request body and hash it
        body_bytes = await request.body()
        req_hash = hashlib.sha256(body_bytes).hexdigest()

        cached = self.store.get(idempotency_key)
        if cached:
            cached_hash, status_code, cached_body, cached_headers = cached
            if cached_hash != req_hash:
                # Key reused with different payload -> 409 Conflict
                problem = ProblemDetail(
                    type="https://yolbars.app/errors/idempotency-conflict",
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

            # Replay cached response
            resp_headers = dict(cached_headers)
            resp_headers["X-Cache-Lookup"] = "HIT-IDEMPOTENT"
            return Response(
                content=cached_body,
                status_code=status_code,
                headers=resp_headers,
                media_type="application/json",
            )

        response = await call_next(request)

        # Only cache successful/client error mutative responses
        if response.status_code < 500:
            resp_body = [section async for section in response.body_iterator]
            response.body_iterator = _iterate_in_chunks(resp_body)
            full_body = b"".join(resp_body)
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
