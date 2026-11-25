"""Health and readiness probes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import ORJSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe — always 200 when process is alive."""
    return {"status": "ok"}


@router.get("/ready")
async def ready(
    db: Annotated[AsyncSession, Depends(get_session)],
) -> ORJSONResponse:
    """Readiness probe — 503 (no body) when DB is unreachable."""
    try:
        await db.execute(text("SELECT 1"))
        return ORJSONResponse({"status": "ready"})
    except Exception:
        return ORJSONResponse(status_code=503, content=None)
