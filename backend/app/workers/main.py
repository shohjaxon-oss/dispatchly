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


async def process_outbox(ctx: dict[str, Any]) -> int:
    """Process pending outbox events (called periodically by scheduler)."""
    from app.db.session import get_session
    from app.services.outbox_service import OutboxService

    processed_count = 0
    async for db in get_session():
        outbox_svc = OutboxService(db)
        events = await outbox_svc.fetch_pending_events(limit=50)
        for event in events:
            try:
                logger.info(
                    "dispatching outbox event",
                    event_id=str(event.id),
                    event_type=event.event_type,
                    aggregate_id=event.aggregate_id,
                )
                # In production, dispatch to event bus / webhook / email
                await outbox_svc.mark_processed(event.id)
                processed_count += 1
            except Exception as exc:
                logger.error(
                    "outbox dispatch failed",
                    event_id=str(event.id),
                    error=str(exc),
                )
                await outbox_svc.record_failure(event.id, str(exc))

    return processed_count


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
