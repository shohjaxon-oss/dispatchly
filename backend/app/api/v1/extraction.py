"""API endpoints for structured extraction, evidence verification, and draft approvals."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_session
from app.models.domain import Load, LoadRateItem, LoadStop
from app.models.extraction import ExtractionRecord
from app.models.ingestion import Message
from app.schemas.extraction import (
    DraftApproveRequest,
    ExtractionApproveRequest,
    ExtractionPreviewRequest,
    ExtractionResponse,
    ExtractionUpdateRequest,
)
from app.services.extraction.drafting import (
    approve_and_enqueue_draft,
    build_fact_sheet,
    generate_reply_drafts,
)
from app.services.extraction.extractor import ExtractionService

router = APIRouter(tags=["Extraction"])
extractor = ExtractionService()


@router.post("/extraction/preview", status_code=status.HTTP_200_OK)
async def preview_extraction(
    payload: ExtractionPreviewRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Runs structured extraction and evidence verification on raw text without persistence."""
    result = extractor.extract(raw_text=payload.raw_text)
    ext_data = result["extracted_data"]
    origin = ext_data.get("origin") or {}
    dest = ext_data.get("destination") or {}
    broker = ext_data.get("broker") or {}

    fact_sheet = build_fact_sheet(ext_data)
    drafts = generate_reply_drafts(fact_sheet)

    return {
        "message_type": result["message_type"],
        "origin_city": origin.get("city", ""),
        "origin_state": origin.get("state", ""),
        "destination_city": dest.get("city", ""),
        "destination_state": dest.get("state", ""),
        "pickup_window": origin.get("earliest_time", ""),
        "delivery_window": dest.get("earliest_time", ""),
        "equipment": ext_data.get("equipment") or "other",
        "weight_lb": ext_data.get("weight_lbs"),
        "miles": ext_data.get("miles"),
        "rate_usd": ext_data.get("rate_total_usd"),
        "commodity": ext_data.get("commodity") or "",
        "broker_name": broker.get("name") or "",
        "broker_mc": broker.get("mc_number") or "",
        "confidence": result["confidence_scores"].get("overall", 0.0),
        "confidence_scores": result["confidence_scores"],
        "source_spans": [
            {
                "field": s["field"],
                "start": s["char_start"],
                "end": s["char_end"],
                "snippet": s["text_snippet"],
            }
            for s in result["evidence_spans"]
        ],
        "needs_review": result["needs_review"],
        "draft_reply_en": drafts["interest"],
        "counter_reply_en": drafts["counter"],
        "accept_reply_en": drafts["interest"],
    }


@router.post("/messages/{message_id}/extract", response_model=ExtractionResponse, status_code=status.HTTP_201_CREATED)
async def extract_message(
    message_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> ExtractionRecord:
    """Extracts structured entities from an existing inbound message and stores the record."""
    org_id = user.org_id

    stmt = select(Message).where(Message.id == message_id, Message.organization_id == org_id)
    msg = (await db.execute(stmt)).scalars().first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")

    text_to_extract = msg.clean_text or msg.snippet or msg.subject
    result = extractor.extract(
        raw_text=text_to_extract,
        received_at=msg.created_at,
        sender_email=msg.sender,
    )

    record = ExtractionRecord(
        organization_id=org_id,
        message_id=msg.id,
        raw_text=text_to_extract,
        message_type=result["message_type"],
        extracted_data=result["extracted_data"],
        confidence_scores=result["confidence_scores"],
        evidence_spans=result["evidence_spans"],
        status="needs_review" if result["needs_review"] else "extracted",
        needs_review=result["needs_review"],
    )
    db.add(record)
    msg.stage = "extracted"
    await db.commit()
    await db.refresh(record)
    return record


@router.get("/messages/{message_id}/extractions", response_model=list[ExtractionResponse])
async def get_message_extractions(
    message_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> list[ExtractionRecord]:
    """Retrieves all extraction records for a given message."""
    stmt = (
        select(ExtractionRecord)
        .where(
            ExtractionRecord.message_id == message_id,
            ExtractionRecord.organization_id == user.org_id,
        )
        .order_by(ExtractionRecord.created_at.desc())
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.patch("/extractions/{extraction_id}", response_model=ExtractionResponse)
async def update_extraction(
    extraction_id: uuid.UUID,
    payload: ExtractionUpdateRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> ExtractionRecord:
    """Human edits to extracted entities or status."""
    stmt = select(ExtractionRecord).where(
        ExtractionRecord.id == extraction_id,
        ExtractionRecord.organization_id == user.org_id,
    )
    record = (await db.execute(stmt)).scalars().first()
    if not record:
        raise HTTPException(status_code=404, detail="Extraction not found")

    if payload.extracted_data is not None:
        record.extracted_data = payload.extracted_data
    if payload.status is not None:
        record.status = payload.status
    if payload.needs_review is not None:
        record.needs_review = payload.needs_review

    record.reviewed_by_id = user.user_id
    record.reviewed_at = datetime.now(UTC)

    await db.commit()
    await db.refresh(record)
    return record


@router.post("/extractions/{extraction_id}/approve", status_code=status.HTTP_200_OK)
async def approve_extraction(
    extraction_id: uuid.UUID,
    payload: ExtractionApproveRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Approves extraction and optionally creates a real Load model record."""
    org_id = user.org_id

    stmt = select(ExtractionRecord).where(
        ExtractionRecord.id == extraction_id,
        ExtractionRecord.organization_id == org_id,
    )
    record = (await db.execute(stmt)).scalars().first()
    if not record:
        raise HTTPException(status_code=404, detail="Extraction not found")

    record.status = "approved"
    record.needs_review = False
    record.reviewed_by_id = user.user_id
    record.reviewed_at = datetime.now(UTC)

    created_load_id: str | None = None

    if payload.create_load:
        ext = record.extracted_data
        origin = ext.get("origin") or {}
        dest = ext.get("destination") or {}

        load = Load(
            organization_id=org_id,
            carrier_id=payload.carrier_id,
            status="draft",
            equipment_type=ext.get("equipment") or "dry_van",
            weight_lbs=ext.get("weight_lbs"),
            commodity=ext.get("commodity"),
            target_rate=ext.get("rate_total_usd"),
            currency="USD",
        )
        db.add(load)
        await db.flush()

        origin_stop = LoadStop(
            organization_id=org_id,
            load_id=load.id,
            stop_sequence=1,
            stop_type="pickup",
            address_raw=f"{origin.get('city', '')}, {origin.get('state', '')}",
            city=origin.get("city", "Unknown"),
            state=origin.get("state", "XX"),
            country="USA",
        )
        dest_stop = LoadStop(
            organization_id=org_id,
            load_id=load.id,
            stop_sequence=2,
            stop_type="delivery",
            address_raw=f"{dest.get('city', '')}, {dest.get('state', '')}",
            city=dest.get("city", "Unknown"),
            state=dest.get("state", "XX"),
            country="USA",
        )
        db.add_all([origin_stop, dest_stop])

        if ext.get("rate_total_usd"):
            rate_item = LoadRateItem(
                organization_id=org_id,
                load_id=load.id,
                item_type="linehaul",
                amount=ext["rate_total_usd"],
                currency="USD",
            )
            db.add(rate_item)

        record.load_id = load.id
        created_load_id = str(load.id)

    await db.commit()
    await db.refresh(record)

    return {
        "extraction_id": str(record.id),
        "status": record.status,
        "load_id": created_load_id,
    }


@router.post("/extractions/{extraction_id}/draft", status_code=status.HTTP_200_OK)
async def generate_drafts_endpoint(
    extraction_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Generates fact-verified reply drafts for an extraction record."""
    stmt = select(ExtractionRecord).where(
        ExtractionRecord.id == extraction_id,
        ExtractionRecord.organization_id == user.org_id,
    )
    record = (await db.execute(stmt)).scalars().first()
    if not record:
        raise HTTPException(status_code=404, detail="Extraction not found")

    fact_sheet = build_fact_sheet(record.extracted_data)
    drafts = generate_reply_drafts(fact_sheet)
    record.draft_data = drafts
    await db.commit()

    return {"drafts": drafts}


@router.post("/extractions/{extraction_id}/draft/approve", status_code=status.HTTP_200_OK)
async def approve_draft_endpoint(
    extraction_id: uuid.UUID,
    payload: DraftApproveRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Approves a draft reply, stores HMAC audit log, and enqueues to transactional outbox."""
    stmt = select(ExtractionRecord).where(
        ExtractionRecord.id == extraction_id,
        ExtractionRecord.organization_id == user.org_id,
    )
    record = (await db.execute(stmt)).scalars().first()
    if not record:
        raise HTTPException(status_code=404, detail="Extraction not found")

    if not record.draft_data or payload.draft_key not in record.draft_data:
        fact_sheet = build_fact_sheet(record.extracted_data)
        record.draft_data = generate_reply_drafts(fact_sheet)

    draft_body = record.draft_data[payload.draft_key]
    recipient = payload.recipient_email or (record.extracted_data.get("broker") or {}).get("rep_email") or "broker@example.com"
    subject = f"Re: Freight Opportunity {record.extracted_data.get('reference_numbers', [''])[0]}"

    outbox_event = await approve_and_enqueue_draft(
        session=db,
        organization_id=user.org_id,
        user_id=user.user_id,
        extraction_id=record.id,
        draft_key=payload.draft_key,
        draft_body=draft_body,
        recipient_email=recipient,
        subject=subject,
    )

    record.draft_approved = True
    record.draft_approved_key = payload.draft_key
    await db.commit()

    return {
        "success": True,
        "outbox_id": str(outbox_event.id),
        "draft_key": payload.draft_key,
    }
