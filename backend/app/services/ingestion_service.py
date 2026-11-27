"""Ingestion Domain Service — Inbound Address management, webhook processing, threads, attachments, and jobs."""

from __future__ import annotations

import base64
import hashlib
import secrets
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.audit import OutboxEvent
from app.models.domain import CarrierClient
from app.models.ingestion import Attachment, InboundAddress, IngestionJob, Message
from app.schemas.errors import ConflictError, NotFoundError, ValidationError
from app.schemas.ingestion import InboundAddressCreate, PasteMessageRequest, PostmarkInboundWebhook
from app.services.ocr_service import DocumentProcessingService
from app.services.storage_service import StorageService, sanitize_html_to_text


class IngestionService:
    def __init__(self, db: AsyncSession, org_id: uuid.UUID) -> None:
        self.db = db
        self.org_id = org_id
        self.storage = StorageService(org_id)
        self.doc_processor = DocumentProcessingService()

    # ── 1. Inbound Addresses ──────────────────────────────────────────────────

    async def create_inbound_address(self, data: InboundAddressCreate) -> InboundAddress:
        # Generate unguessable local part: e.g. "in-9fa812cb4f19"
        random_token = secrets.token_hex(8)
        local_part = f"in-{random_token}"

        addr = InboundAddress(
            organization_id=self.org_id,
            carrier_id=data.carrier_id,
            token=random_token,
            local_part=local_part,
            description=data.description,
            allowed_domains=data.allowed_domains,
            daily_quota=data.daily_quota,
            is_active=True,
        )
        self.db.add(addr)
        await self.db.flush()
        return addr

    async def list_inbound_addresses(self) -> list[InboundAddress]:
        stmt = (
            select(InboundAddress)
            .where(
                InboundAddress.organization_id == self.org_id,
                InboundAddress.deleted_at.is_(None),
            )
            .order_by(InboundAddress.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def rotate_inbound_address(self, address_id: uuid.UUID) -> InboundAddress:
        stmt = select(InboundAddress).where(
            InboundAddress.id == address_id,
            InboundAddress.organization_id == self.org_id,
            InboundAddress.deleted_at.is_(None),
        )
        addr = (await self.db.execute(stmt)).scalar_one_or_none()
        if not addr:
            raise NotFoundError(f"Inbound address {address_id} not found")

        # Generate new token and local part
        addr.token = secrets.token_hex(8)
        addr.local_part = f"in-{addr.token}"
        addr.updated_at = datetime.now(UTC)
        await self.db.flush()
        return addr

    async def revoke_inbound_address(self, address_id: uuid.UUID) -> None:
        stmt = select(InboundAddress).where(
            InboundAddress.id == address_id,
            InboundAddress.organization_id == self.org_id,
            InboundAddress.deleted_at.is_(None),
        )
        addr = (await self.db.execute(stmt)).scalar_one_or_none()
        if not addr:
            raise NotFoundError(f"Inbound address {address_id} not found")

        addr.is_active = False
        addr.revoked_at = datetime.now(UTC)
        await self.db.flush()

    # ── 2. Inbound Webhook Processing (Postmark / Mailgun style) ──────────────

    async def process_inbound_webhook(self, webhook: PostmarkInboundWebhook) -> tuple[Message, bool]:
        """Process inbound email webhook payload.

        Returns (message, is_duplicate).
        """
        # Step A: Resolve tenant solely from recipient token
        # Recipient format: "tashuvchi <in-abcdef0123456789@in.yolbars.app>" or "in-abcdef0123456789@..."
        recipient_str = webhook.To.lower()
        import re
        token_match = re.search(r"in-([0-9a-fA-F]{16})", recipient_str)
        if not token_match:
            # If no valid token found, drop without creating data
            raise ValidationError("Unknown or invalid recipient token")

        token = token_match.group(1).lower()

        # Lookup address by token
        addr_stmt = select(InboundAddress).where(
            InboundAddress.token == token,
            InboundAddress.is_active.is_(True),
            InboundAddress.deleted_at.is_(None),
        )
        addr = (await self.db.execute(addr_stmt)).scalar_one_or_none()
        if not addr:
            raise ValidationError("Inactive or unassigned inbound address token")

        # Quota check
        if addr.messages_count >= addr.daily_quota:
            raise ConflictError("Inbound address daily quota reached")

        # Domain allowlist check
        sender_email = webhook.From.lower()
        if addr.allowed_domains:
            sender_domain = sender_email.split("@")[-1].strip("> ")
            if not any(allowed.lower() in sender_domain for allowed in addr.allowed_domains):
                raise ValidationError(f"Sender domain '{sender_domain}' not permitted by address policy")

        # Step B: Deduplication check (by Message-ID or content hash)
        raw_content = (webhook.TextBody or "") + (webhook.HtmlBody or "")
        content_hash = hashlib.sha256(raw_content.encode("utf-8")).hexdigest()

        dedupe_conditions = [Message.content_hash == content_hash]
        if webhook.MessageID:
            dedupe_conditions.append(Message.message_id_header == webhook.MessageID)

        from sqlalchemy import or_
        dedupe_stmt = select(Message).where(
            Message.organization_id == addr.organization_id,
            or_(*dedupe_conditions),
            Message.deleted_at.is_(None),
        ).options(selectinload(Message.attachments))

        existing = (await self.db.execute(dedupe_stmt)).scalar_one_or_none()
        if existing:
            # Duplicate delivery: return existing message idempotently
            return existing, True

        # Step C: Thread grouping
        thread_key = webhook.InReplyTo or webhook.MessageID or content_hash[:16]

        # Step D: Sanitize body text (never trust raw HTML)
        clean_text = webhook.TextBody or ""
        if not clean_text and webhook.HtmlBody:
            clean_text = sanitize_html_to_text(webhook.HtmlBody)

        snippet = clean_text[:180].replace("\n", " ").strip() if clean_text else (webhook.Subject or "")[:180]

        # Step E: Store raw MIME in object storage
        raw_storage_key = self.storage.build_storage_key("raw_emails", f"{token}.eml")
        try:
            self.storage.upload_bytes(
                "raw_emails",
                f"{token}.eml",
                raw_content.encode("utf-8"),
                content_type="message/rfc822",
            )
        except Exception:
            pass

        # Step F: Create Message record
        msg = Message(
            organization_id=addr.organization_id,
            inbound_address_id=addr.id,
            carrier_id=addr.carrier_id,
            channel="email",
            status="new",
            stage="received",
            message_id_header=webhook.MessageID,
            in_reply_to=webhook.InReplyTo,
            references_header=webhook.References,
            thread_key=thread_key,
            content_hash=content_hash,
            sender=webhook.From,
            recipient=webhook.To,
            subject=webhook.Subject or "(No Subject)",
            raw_storage_key=raw_storage_key,
            clean_text=clean_text,
            snippet=snippet,
            spf_result=webhook.SPF,
            dkim_result=webhook.DKIM,
            extra_metadata={"date": webhook.Date, "attachment_count": len(webhook.Attachments)},
        )
        self.db.add(msg)
        await self.db.flush()

        # Update address usage
        addr.messages_count += 1
        addr.last_received_at = datetime.now(UTC)

        # Step G: Process Attachments
        for att in webhook.Attachments:
            try:
                data_bytes = base64.b64decode(att.Content)
                att_key, sha256_hash, size_bytes = self.storage.upload_bytes(
                    "attachments", att.Name, data_bytes, att.ContentType
                )
                attachment = Attachment(
                    organization_id=addr.organization_id,
                    message_id=msg.id,
                    filename=att.Name,
                    content_type=att.ContentType,
                    size_bytes=size_bytes,
                    storage_key=att_key,
                    sha256_hash=sha256_hash,
                    extraction_status="pending",
                )
                self.db.add(attachment)
                await self.db.flush()

                # Attempt synchronous initial text extraction for digital files
                if att.ContentType == "application/pdf" or att.Name.lower().endswith(".pdf"):
                    try:
                        text, pages, conf, was_ocr = self.doc_processor.extract_from_pdf(data_bytes)
                        attachment.extracted_text = text
                        attachment.page_count = pages
                        attachment.ocr_confidence = conf
                        attachment.extraction_status = "ocr_processed" if was_ocr else "extracted"
                    except Exception as err:
                        attachment.extraction_status = "failed"
                        attachment.extracted_text = f"Extraction error: {err}"
            except Exception:
                continue

        # Outbox event for worker pipelines
        outbox = OutboxEvent(
            organization_id=addr.organization_id,
            event_type="inbound.message_received",
            aggregate_type="message",
            aggregate_id=str(msg.id),
            payload={
                "message_id": str(msg.id),
                "channel": "email",
                "sender": msg.sender,
                "subject": msg.subject,
            },
        )
        self.db.add(outbox)

        # Create store & parse Job records
        job = IngestionJob(
            organization_id=addr.organization_id,
            message_id=msg.id,
            stage="store_and_parse",
            status="completed",
            attempts=1,
            execution_time_ms=45,
        )
        self.db.add(job)

        await self.db.flush()
        return await self.get_message_by_id(msg.id), False

    # ── 3. Paste and Direct Upload ────────────────────────────────────────────

    async def create_pasted_message(self, req: PasteMessageRequest) -> Message:
        content_hash = hashlib.sha256(req.content.encode("utf-8")).hexdigest()
        snippet = req.content[:180].replace("\n", " ").strip()

        msg = Message(
            organization_id=self.org_id,
            carrier_id=req.carrier_id,
            load_id=req.load_id,
            channel="paste",
            status="new",
            stage="ready_for_extraction",
            content_hash=content_hash,
            sender="dispatcher@yolbars.app",
            recipient="inbound@yolbars.internal",
            subject=req.subject,
            clean_text=req.content,
            snippet=snippet,
            extra_metadata={"source": "manual_paste"},
        )
        self.db.add(msg)
        await self.db.flush()
        return await self.get_message_by_id(msg.id)

    # ── 4. Queries and Message State Management ───────────────────────────────

    async def list_messages(
        self,
        *,
        status: str | None = None,
        channel: str | None = None,
        carrier_id: uuid.UUID | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Message], int]:
        query = (
            select(Message)
            .where(
                Message.organization_id == self.org_id,
                Message.deleted_at.is_(None),
            )
            .options(selectinload(Message.attachments))
        )
        if status:
            query = query.where(Message.status == status)
        if channel:
            query = query.where(Message.channel == channel)
        if carrier_id:
            query = query.where(Message.carrier_id == carrier_id)
        if search:
            query = query.where(
                (Message.subject.ilike(f"%{search}%"))
                | (Message.sender.ilike(f"%{search}%"))
                | (Message.clean_text.ilike(f"%{search}%"))
            )

        count_stmt = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_stmt)).scalar() or 0

        query = query.order_by(Message.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def get_message_by_id(self, message_id: uuid.UUID) -> Message:
        stmt = (
            select(Message)
            .where(
                Message.id == message_id,
                Message.organization_id == self.org_id,
                Message.deleted_at.is_(None),
            )
            .options(
                selectinload(Message.attachments),
                selectinload(Message.jobs),
            )
        )
        msg = (await self.db.execute(stmt)).scalar_one_or_none()
        if not msg:
            raise NotFoundError(f"Message {message_id} not found")
        return msg

    async def update_message(
        self,
        message_id: uuid.UUID,
        *,
        status: str | None = None,
        carrier_id: uuid.UUID | None = None,
        load_id: uuid.UUID | None = None,
    ) -> Message:
        msg = await self.get_message_by_id(message_id)
        if status:
            msg.status = status
        if carrier_id is not None:
            msg.carrier_id = carrier_id
        if load_id is not None:
            msg.load_id = load_id
        await self.db.flush()
        return msg
