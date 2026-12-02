"""Inbound Email, Ingestion, File Storage, and Inbox API endpoints."""

from __future__ import annotations

import hashlib
import hmac
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Header, Query, Request, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.core.config import get_settings
from app.db.session import get_session
from app.models.ingestion import Message
from app.schemas.errors import (
    UnauthorizedError,
)
from app.schemas.ingestion import (
    AttachmentResponse,
    InboundAddressCreate,
    InboundAddressResponse,
    MessageResponse,
    MessageUpdate,
    PasteMessageRequest,
    PostmarkInboundWebhook,
)
from app.services.ingestion_service import IngestionService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/inbound", tags=["inbound"])


def _svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> IngestionService:
    return IngestionService(db, user.org_id)


# ── Inbound Webhook (Postmark / Mailgun compatible signature) ─────────────────


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def inbound_webhook(
    request: Request,
    payload: PostmarkInboundWebhook,
    db: Annotated[AsyncSession, Depends(get_session)],
    x_postmark_signature: Annotated[str | None, Header()] = None,
    x_webhook_timestamp: Annotated[str | None, Header()] = None,
) -> dict[str, str | bool]:
    """Inbound email receiver endpoint.

    Authenticates mandatory webhook HMAC signature + optional replay timestamp.
    """
    settings = get_settings()
    webhook_secret = settings.inbound_webhook_secret.strip()
    if not webhook_secret:
        raise UnauthorizedError("Inbound webhook secret is not configured")
    if not x_postmark_signature:
        raise UnauthorizedError("Missing inbound webhook signature")

    if x_webhook_timestamp is not None:
        import time

        try:
            ts = int(x_webhook_timestamp)
        except ValueError as exc:
            raise UnauthorizedError("Invalid webhook timestamp header") from exc
        if abs(time.time() - ts) > settings.inbound_webhook_max_age_seconds:
            raise UnauthorizedError("Stale inbound webhook timestamp")

    body_bytes = await request.body()
    expected = hmac.new(
        webhook_secret.encode("utf-8"),
        body_bytes,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, x_postmark_signature):
        raise UnauthorizedError("Invalid inbound webhook signature")

    # Ingestion service with dummy org (will be resolved strictly from recipient token)
    svc = IngestionService(db, uuid.uuid4())
    msg, is_dup = await svc.process_inbound_webhook(payload)
    await db.commit()

    return {
        "status": "success",
        "message_id": str(msg.id),
        "duplicate": is_dup,
    }


# ── Forwarding Addresses ──────────────────────────────────────────────────────


@router.post("/addresses", response_model=InboundAddressResponse, status_code=status.HTTP_201_CREATED)
async def create_address(
    data: InboundAddressCreate,
    svc: Annotated[IngestionService, Depends(_svc)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> InboundAddressResponse:
    addr = await svc.create_inbound_address(data)
    await db.commit()
    email_addr = f"{addr.local_part}@{get_settings().inbound_email_domain}"
    return InboundAddressResponse(
        id=addr.id,
        organization_id=addr.organization_id,
        carrier_id=addr.carrier_id,
        token=addr.token,
        email_address=email_addr,
        local_part=addr.local_part,
        description=addr.description,
        is_active=addr.is_active,
        allowed_domains=addr.allowed_domains,
        daily_quota=addr.daily_quota,
        messages_count=addr.messages_count,
        created_at=addr.created_at,
    )


@router.get("/addresses", response_model=list[InboundAddressResponse])
async def list_addresses(
    svc: Annotated[IngestionService, Depends(_svc)],
) -> list[InboundAddressResponse]:
    addrs = await svc.list_inbound_addresses()
    return [
        InboundAddressResponse(
            id=a.id,
            organization_id=a.organization_id,
            carrier_id=a.carrier_id,
            token=a.token,
            email_address=f"{a.local_part}@in.yolbars.app",
            local_part=a.local_part,
            description=a.description,
            is_active=a.is_active,
            allowed_domains=a.allowed_domains,
            daily_quota=a.daily_quota,
            messages_count=a.messages_count,
            created_at=a.created_at,
        )
        for a in addrs
    ]


@router.post("/addresses/{address_id}/rotate", response_model=InboundAddressResponse)
async def rotate_address(
    address_id: uuid.UUID,
    svc: Annotated[IngestionService, Depends(_svc)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> InboundAddressResponse:
    addr = await svc.rotate_inbound_address(address_id)
    await db.commit()
    return InboundAddressResponse(
        id=addr.id,
        organization_id=addr.organization_id,
        carrier_id=addr.carrier_id,
        token=addr.token,
        email_address=f"{addr.local_part}@in.yolbars.app",
        local_part=addr.local_part,
        description=addr.description,
        is_active=addr.is_active,
        allowed_domains=addr.allowed_domains,
        daily_quota=addr.daily_quota,
        messages_count=addr.messages_count,
        created_at=addr.created_at,
    )


@router.delete("/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_address(
    address_id: uuid.UUID,
    svc: Annotated[IngestionService, Depends(_svc)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await svc.revoke_inbound_address(address_id)
    await db.commit()


# ── Messages & Inbox ──────────────────────────────────────────────────────────


@router.get("/messages")
async def list_messages(
    svc: Annotated[IngestionService, Depends(_svc)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
    status: str | None = None,
    channel: str | None = None,
    carrier_id: uuid.UUID | None = None,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    items, total = await svc.list_messages(
        status=status,
        channel=channel,
        carrier_id=carrier_id,
        search=search,
        limit=limit,
        offset=offset,
    )
    storage = StorageService(user.org_id)
    out: list[MessageResponse] = []
    for m in items:
        att_responses = [
            AttachmentResponse(
                id=a.id,
                filename=a.filename,
                content_type=a.content_type,
                size_bytes=a.size_bytes,
                sha256_hash=a.sha256_hash,
                extraction_status=a.extraction_status,
                extracted_text=a.extracted_text,
                ocr_confidence=a.ocr_confidence,
                page_count=a.page_count,
                download_url=storage.generate_presigned_download_url(a.storage_key),
                created_at=a.created_at,
            )
            for a in m.attachments
        ]
        out.append(
            MessageResponse(
                id=m.id,
                organization_id=m.organization_id,
                inbound_address_id=m.inbound_address_id,
                carrier_id=m.carrier_id,
                load_id=m.load_id,
                channel=m.channel,
                status=m.status,
                stage=m.stage,
                sender=m.sender,
                recipient=m.recipient,
                subject=m.subject,
                clean_text=m.clean_text,
                snippet=m.snippet,
                thread_key=m.thread_key,
                spf_result=m.spf_result,
                dkim_result=m.dkim_result,
                dmarc_result=m.dmarc_result,
                is_quarantined=m.is_quarantined,
                quarantine_reason=m.quarantine_reason,
                extra_metadata=m.extra_metadata or {},
                attachments=att_responses,
                created_at=m.created_at,
            )
        )
    return {"items": out, "total": total}


@router.get("/messages/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: uuid.UUID,
    svc: Annotated[IngestionService, Depends(_svc)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> MessageResponse:
    m = await svc.get_message_by_id(message_id)
    storage = StorageService(user.org_id)
    att_responses = [
        AttachmentResponse(
            id=a.id,
            filename=a.filename,
            content_type=a.content_type,
            size_bytes=a.size_bytes,
            sha256_hash=a.sha256_hash,
            extraction_status=a.extraction_status,
            extracted_text=a.extracted_text,
            ocr_confidence=a.ocr_confidence,
            page_count=a.page_count,
            download_url=storage.generate_presigned_download_url(a.storage_key),
            created_at=a.created_at,
        )
        for a in m.attachments
    ]
    return MessageResponse(
        id=m.id,
        organization_id=m.organization_id,
        inbound_address_id=m.inbound_address_id,
        carrier_id=m.carrier_id,
        load_id=m.load_id,
        channel=m.channel,
        status=m.status,
        stage=m.stage,
        sender=m.sender,
        recipient=m.recipient,
        subject=m.subject,
        clean_text=m.clean_text,
        snippet=m.snippet,
        thread_key=m.thread_key,
        spf_result=m.spf_result,
        dkim_result=m.dkim_result,
        dmarc_result=m.dmarc_result,
        is_quarantined=m.is_quarantined,
        quarantine_reason=m.quarantine_reason,
        extra_metadata=m.extra_metadata or {},
        attachments=att_responses,
        created_at=m.created_at,
    )


@router.patch("/messages/{message_id}", response_model=MessageResponse)
async def update_message(
    message_id: uuid.UUID,
    data: MessageUpdate,
    svc: Annotated[IngestionService, Depends(_svc)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> MessageResponse:
    await svc.update_message(
        message_id,
        status=data.status,
        carrier_id=data.carrier_id,
        load_id=data.load_id,
    )
    await db.commit()
    return await get_message(message_id, svc, user)


# ── Paste & Direct File Upload ────────────────────────────────────────────────


@router.post("/paste", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def paste_message(
    data: PasteMessageRequest,
    svc: Annotated[IngestionService, Depends(_svc)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> MessageResponse:
    m = await svc.create_pasted_message(data)
    await db.commit()
    return await get_message(m.id, svc, user)


@router.post("/upload", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    svc: Annotated[IngestionService, Depends(_svc)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    file: UploadFile = File(...),
    carrier_id: uuid.UUID | None = None,
    load_id: uuid.UUID | None = None,
) -> MessageResponse:
    content = await file.read()
    # Create wrapper message

    from app.models.ingestion import Attachment

    storage = StorageService(user.org_id)
    att_key, sha256_hash, size_bytes = storage.upload_bytes(
        "uploads", file.filename or "upload", content, file.content_type or "application/octet-stream"
    )

    clean_snippet = f"Direct upload: {file.filename} ({size_bytes} bytes)"
    msg = Message(
        organization_id=user.org_id,
        carrier_id=carrier_id,
        load_id=load_id,
        channel="upload",
        status="new",
        stage="ready_for_extraction",
        content_hash=sha256_hash,
        sender=user.email,
        recipient="uploads@yolbars.internal",
        subject=f"Upload: {file.filename}",
        clean_text=clean_snippet,
        snippet=clean_snippet,
        extra_metadata={"original_filename": file.filename},
    )
    db.add(msg)
    await db.flush()

    att = Attachment(
        organization_id=user.org_id,
        message_id=msg.id,
        filename=file.filename or "file",
        content_type=file.content_type or "application/octet-stream",
        size_bytes=size_bytes,
        storage_key=att_key,
        sha256_hash=sha256_hash,
        extraction_status="pending",
    )
    db.add(att)

    # Initial extraction if PDF
    if (file.filename or "").lower().endswith(".pdf"):
        try:
            doc_proc = svc.doc_processor
            text, pages, conf, was_ocr = doc_proc.extract_from_pdf(content)
            att.extracted_text = text
            att.page_count = pages
            att.ocr_confidence = conf
            att.extraction_status = "ocr_processed" if was_ocr else "extracted"
        except Exception as err:
            att.extraction_status = "failed"
            att.extracted_text = str(err)

    await db.commit()
    return await get_message(msg.id, svc, user)
