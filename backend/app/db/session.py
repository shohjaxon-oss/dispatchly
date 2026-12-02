"""Database engine and async session factory."""

from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


async def init_db() -> None:
    """Create the PostgreSQL engine and session factory. Called once at startup."""
    global _engine, _session_factory
    settings = get_settings()
    db_url = str(settings.database_url)
    if db_url.startswith("sqlite"):
        raise RuntimeError(
            "SQLite is prohibited per Z1 PostgreSQL-only policy. "
            "Configure YOLBARS_DATABASE_URL=postgresql+asyncpg://..."
        )

    _engine = create_async_engine(
        db_url,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_timeout=settings.database_pool_timeout,
        pool_pre_ping=True,
        echo=settings.debug,
    )
    _session_factory = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def set_rls_org_id(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """Bind tenant context to the current PostgreSQL transaction for RLS enforcement."""
    await session.execute(
        text("SELECT set_config('app.org_id', :org_id, true)"),
        {"org_id": str(organization_id)},
    )


async def set_rls_user_id(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Bind authenticated user context for pre-tenant membership lookup during login."""
    await session.execute(
        text("SELECT set_config('app.user_id', :user_id, true)"),
        {"user_id": str(user_id)},
    )


async def close_db() -> None:
    """Dispose the engine. Called at shutdown."""
    global _engine
    if _engine:
        await _engine.dispose()
        _engine = None


def get_engine() -> AsyncEngine:
    if _engine is None:
        raise RuntimeError("Database engine not initialised. Call init_db() first.")
    return _engine


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency — yields a new async session per request."""
    if _session_factory is None:
        raise RuntimeError("Session factory not initialised. Call init_db() first.")
    async with _session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
