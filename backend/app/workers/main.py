"""arq worker entry point."""

from __future__ import annotations

from typing import Any, ClassVar

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger

logger = get_logger(__name__)


async def startup(ctx: dict[str, Any]) -> None:
    """Worker startup — initialise DB and connections."""
    settings = get_settings()
    configure_logging(log_level=settings.log_level)
    logger.info("worker starting", env=settings.environment)

    from app.db.session import init_db
    await init_db()


async def shutdown(ctx: dict[str, Any]) -> None:
    """Worker shutdown — close connections."""
    from app.db.session import close_db
    await close_db()
    logger.info("worker stopped")


# ── Background tasks ──────────────────────────────────────────────────────────

async def process_outbox(ctx: dict[str, Any]) -> None:
    """Process pending outbox events (called periodically by scheduler)."""
    # TODO: implement in 02.4
    logger.debug("process_outbox: placeholder — implement in 02.4")


class WorkerSettings:
    """arq worker configuration."""

    functions: ClassVar = [process_outbox]
    on_startup = startup
    on_shutdown = shutdown
    keep_result = 60  # seconds


if __name__ == "__main__":
    import asyncio

    from arq import run_worker
    asyncio.run(run_worker(WorkerSettings))  # type: ignore[arg-type]
