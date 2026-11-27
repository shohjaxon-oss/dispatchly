"""arq worker entry point with outbox and document ingestion pipelines."""

from __future__ import annotations

import uuid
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


async def process_document_pipeline(ctx: dict[str, Any], message_id_str: str) -> bool:
    """Idempotent stage-driven ingestion task: store -> parse -> text_extract -> ready."""
    from app.db.session import get_session
    from app.models.ingestion import IngestionJob, Message
    from app.services.ingestion_service import IngestionService

    msg_id = uuid.UUID(message_id_str)
    async for db in get_session():
        msg = await db.get(Message, msg_id)
        if not msg:
            return False

        svc = IngestionService(db, msg.organization_id)
        job = IngestionJob(
            organization_id=msg.organization_id,
            message_id=msg.id,
            stage="pipeline_run",
            status="running",
            attempts=1,
        )
        db.add(job)
        await db.flush()

        try:
            # Advance stage idempotently
            if msg.stage == "received":
                msg.stage = "parsed"
            if msg.stage == "parsed":
                msg.stage = "ready_for_extraction"

            job.status = "completed"
            await db.commit()
            return True
        except Exception as exc:
            job.status = "failed"
            job.last_error = str(exc)
            msg.status = "failed"
            await db.commit()
            return False

    return False


class WorkerSettings:
    """arq worker configuration."""

    functions: ClassVar = [process_outbox, process_document_pipeline]
    on_startup = startup
    on_shutdown = shutdown
    keep_result = 60  # seconds


if __name__ == "__main__":
    import asyncio

    from arq import run_worker

    asyncio.run(run_worker(WorkerSettings))  # type: ignore[arg-type]
