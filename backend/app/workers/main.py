"""arq worker entry point with outbox, ingestion, check-call, and notification delivery."""

from __future__ import annotations

import smtplib
import uuid
from datetime import UTC, datetime
from email.message import EmailMessage
from typing import Any, ClassVar

from arq import cron
from arq.connections import RedisSettings
from sqlalchemy import select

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

    msg_id = uuid.UUID(message_id_str)
    async for db in get_session():
        msg = await db.get(Message, msg_id)
        if not msg:
            return False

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


async def run_check_call_scheduler(ctx: dict[str, Any]) -> int:
    """Scan active in-transit loads and dispatch driver check-calls via Telegram."""
    from app.db.session import get_session
    from app.integrations.telegram.client import OfficialTelegramBotClient
    from app.models.domain import Load, LoadAssignment
    from app.models.telegram import DriverChannel

    settings = get_settings()
    if not settings.telegram_bot_token:
        return 0

    sent_count = 0
    tg = OfficialTelegramBotClient(bot_token=settings.telegram_bot_token)
    async for db in get_session():
        stmt = (
            select(Load, LoadAssignment.driver_id)
            .join(LoadAssignment, LoadAssignment.load_id == Load.id)
            .where(
                Load.status.in_(("in_transit", "dispatched")),
                Load.deleted_at.is_(None),
                LoadAssignment.is_active.is_(True),
            )
        )
        rows = (await db.execute(stmt)).all()
        for ld, driver_id in rows:
            ch_stmt = select(DriverChannel).where(
                DriverChannel.organization_id == ld.organization_id,
                DriverChannel.driver_id == driver_id,
                DriverChannel.deleted_at.is_(None),
                DriverChannel.status == "active",
            )
            ch = await db.scalar(ch_stmt)
            if not ch or not ch.telegram_chat_id:
                continue
            ref = (ld.reference_numbers[0] if ld.reference_numbers else None) or str(ld.id)[:8]
            try:
                await tg.send_message(
                    ch.telegram_chat_id,
                    f"Check-call for Load #{ref}: please share your current status or location.",
                )
                sent_count += 1
            except Exception as exc:
                logger.warning("check_call_send_failed", load_id=str(ld.id), error=str(exc))

    return sent_count


async def deliver_pending_notifications(ctx: dict[str, Any]) -> int:
    """Deliver queued email and Telegram notifications from NotificationDeliveryLog."""
    from app.db.session import get_session
    from app.integrations.telegram.client import OfficialTelegramBotClient
    from app.models.auth import UserAccount
    from app.models.notification import Notification, NotificationDeliveryLog, NotificationPreference

    settings = get_settings()
    tg = OfficialTelegramBotClient(bot_token=settings.telegram_bot_token) if settings.telegram_bot_token else None
    delivered = 0

    async for db in get_session():
        stmt = (
            select(NotificationDeliveryLog)
            .where(NotificationDeliveryLog.status == "queued")
            .limit(50)
        )
        logs = list((await db.scalars(stmt)).all())
        for log in logs:
            notif = await db.get(Notification, log.notification_id)
            if not notif:
                log.status = "failed"
                log.last_error = "Notification missing"
                continue
            try:
                if log.channel == "telegram":
                    pref = await db.scalar(
                        select(NotificationPreference).where(
                            NotificationPreference.user_id == notif.recipient_user_id,
                            NotificationPreference.organization_id == notif.organization_id,
                        )
                    )
                    if not tg or not pref or not pref.telegram_chat_id:
                        raise ValueError("Telegram bot or user chat_id unconfigured")
                    await tg.send_message(int(pref.telegram_chat_id), f"{notif.title}\n\n{notif.body}")
                elif log.channel == "email":
                    user = await db.get(UserAccount, notif.recipient_user_id)
                    if not user or not user.email:
                        raise ValueError("Recipient email missing")
                    msg = EmailMessage()
                    msg["Subject"] = notif.title
                    msg["From"] = settings.smtp_from_email
                    msg["To"] = user.email
                    msg.set_content(notif.body)
                    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
                        if settings.smtp_tls:
                            smtp.starttls()
                        if settings.smtp_username and settings.smtp_password:
                            smtp.login(settings.smtp_username, settings.smtp_password)
                        smtp.send_message(msg)
                else:
                    raise ValueError(f"Unsupported delivery channel: {log.channel}")

                log.status = "sent"
                log.sent_at = datetime.now(UTC)
                delivered += 1
            except Exception as exc:
                log.status = "failed"
                log.attempts += 1
                log.last_error = str(exc)[:500]
        await db.commit()

    return delivered


class WorkerSettings:
    """arq worker configuration."""

    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    functions: ClassVar = [
        process_outbox,
        process_document_pipeline,
        run_check_call_scheduler,
        deliver_pending_notifications,
    ]
    cron_jobs: ClassVar = [
        cron(process_outbox, minute=None),
        cron(deliver_pending_notifications, minute=None),
        cron(run_check_call_scheduler, minute={0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55}),
    ]
    on_startup = startup
    on_shutdown = shutdown
    keep_result = 60  # seconds


if __name__ == "__main__":
    import asyncio

    from arq import run_worker

    asyncio.run(run_worker(WorkerSettings))  # type: ignore[arg-type]
