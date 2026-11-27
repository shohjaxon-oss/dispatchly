"""FastAPI application factory with lifespan hooks."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import ORJSONResponse

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.middleware import (
    IdempotencyMiddleware,
    RateLimitMiddleware,
    RequestIdMiddleware,
)
from app.db.session import close_db, init_db
from app.schemas.errors import (
    YolbarsError,
    generic_exception_handler,
    validation_error_handler,
    yolbars_error_handler,
)

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle hooks."""
    settings = get_settings()
    configure_logging(
        log_level=settings.log_level,
        json_logs=(settings.environment != "development"),
    )
    logger.info(
        "starting",
        cors_origins=settings.cors_origins,
        env=settings.environment,
        api_prefix=settings.api_prefix,
    )

    await init_db()

    # For SQLite (local dev): auto-create tables if they don't exist.
    settings2 = get_settings()
    if str(settings2.database_url).startswith("sqlite"):
        from app.db.base import Base
        from app.db.session import get_engine
        import app.models.auth  # noqa: F401 — register models with Base
        async with get_engine().begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("sqlite tables created (create_all)")

    logger.info("database pool ready")

    yield

    logger.info("shutting down")
    await close_db()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="YOLBARS Dispatch Platform API",
        docs_url=f"{settings.api_prefix}/docs",
        redoc_url=f"{settings.api_prefix}/redoc",
        openapi_url=f"{settings.api_prefix}/openapi.json",
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
        # Disable debug in production
        debug=settings.debug and settings.environment == "development",
    )

    # ── Exception handlers (RFC 9457 Problem Details) ─────────────────────────
    app.add_exception_handler(YolbarsError, yolbars_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, generic_exception_handler)

    # ── Middleware (order: outer to inner) ────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-Id", "X-Idempotency-Key", "X-RateLimit-Remaining"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(IdempotencyMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestIdMiddleware)

    # ── Routers ───────────────────────────────────────────────────────────────
    from app.api.v1 import router as v1_router

    app.include_router(v1_router, prefix=settings.api_prefix)

    return app


# WSGI/ASGI entry point
app = create_app()
