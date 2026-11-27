"""Unit tests for Extraction API endpoints and handlers."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.api.deps import CurrentUser
from app.api.v1.extraction import (
    approve_draft_endpoint,
    approve_extraction,
    extract_message,
    generate_drafts_endpoint,
    get_message_extractions,
    preview_extraction,
    update_extraction,
)
from app.models.extraction import ExtractionRecord
from app.models.ingestion import Message
from app.schemas.extraction import (
    DraftApproveRequest,
    ExtractionApproveRequest,
    ExtractionPreviewRequest,
    ExtractionUpdateRequest,
)


@pytest.fixture
def mock_user():
    return CurrentUser(
        user_id=uuid.uuid4(),
        org_id=uuid.uuid4(),
        email="dispatcher@test.com",
        role="dispatcher",
        mfa_level=1,
    )


class TestExtractionEndpoints:
    @pytest.mark.asyncio
    async def test_preview_extraction(self, mock_user):
        req = ExtractionPreviewRequest(
            raw_text="Origin: Chicago, IL -> Dallas, TX. Equipment: Dry Van. Rate: $2450. Weight: 38,000 lbs."
        )
        res = await preview_extraction(payload=req, user=mock_user)
        assert res["origin_city"] == "Chicago"
        assert res["origin_state"] == "IL"
        assert res["destination_city"] == "Dallas"
        assert res["destination_state"] == "TX"
        assert res["rate_usd"] == 2450.0
        assert res["confidence"] >= 0.80
        assert "interest" in res["draft_reply_en"].lower() or "$" in res["draft_reply_en"]

    @pytest.mark.asyncio
    async def test_extract_message_and_list(self, mock_user):
        msg_id = uuid.uuid4()
        msg = Message(
            id=msg_id,
            organization_id=mock_user.org_id,
            clean_text="Origin: Atlanta, GA to Miami, FL. Rate $2800. Reefer.",
            snippet="Atlanta to Miami",
            subject="Load Offer",
            sender="broker@chrobinson.com",
            recipient="inbound@yolbars.app",
            content_hash="hash123",
        )

        db = AsyncMock()
        exec_mock = MagicMock()
        exec_mock.scalars.return_value.first.return_value = msg
        db.execute.return_value = exec_mock

        record = await extract_message(message_id=msg_id, db=db, user=mock_user)
        assert record.organization_id == mock_user.org_id
        assert record.extracted_data["origin"]["city"] == "Atlanta"
        assert record.extracted_data["rate_total_usd"] == 2800.0

        # Test listing
        exec_mock_list = MagicMock()
        exec_mock_list.scalars.return_value.all.return_value = [record]
        db.execute.return_value = exec_mock_list
        list_res = await get_message_extractions(message_id=msg_id, db=db, user=mock_user)
        assert len(list_res) == 1

    @pytest.mark.asyncio
    async def test_update_extraction(self, mock_user):
        rec_id = uuid.uuid4()
        record = ExtractionRecord(
            id=rec_id,
            organization_id=mock_user.org_id,
            raw_text="Test",
            extracted_data={},
            confidence_scores={"overall": 0.5},
            status="needs_review",
        )

        db = AsyncMock()
        db.scalar.return_value = None
        exec_mock = MagicMock()
        exec_mock.scalars.return_value.first.return_value = record
        exec_mock.scalar.return_value = None
        db.execute.return_value = exec_mock

        update_req = ExtractionUpdateRequest(
            status="approved",
            extracted_data={"rate_total_usd": 3000.0},
        )
        updated = await update_extraction(extraction_id=rec_id, payload=update_req, db=db, user=mock_user)
        assert updated.status == "approved"
        assert updated.extracted_data["rate_total_usd"] == 3000.0
        assert updated.reviewed_by_id == mock_user.user_id

    @pytest.mark.asyncio
    async def test_approve_extraction_creates_load(self, mock_user):
        rec_id = uuid.uuid4()
        record = ExtractionRecord(
            id=rec_id,
            organization_id=mock_user.org_id,
            raw_text="Origin: Chicago, IL to Dallas, TX. Rate $2450.",
            extracted_data={
                "origin": {"city": "Chicago", "state": "IL"},
                "destination": {"city": "Dallas", "state": "TX"},
                "equipment": "dry_van",
                "rate_total_usd": 2450.0,
            },
            confidence_scores={"overall": 0.95},
            status="extracted",
        )

        db = AsyncMock()
        db.scalar.return_value = None
        exec_mock = MagicMock()
        exec_mock.scalars.return_value.first.return_value = record
        exec_mock.scalar.return_value = None
        db.execute.return_value = exec_mock

        approve_req = ExtractionApproveRequest(create_load=True)
        res = await approve_extraction(extraction_id=rec_id, payload=approve_req, db=db, user=mock_user)
        assert res["status"] == "approved"
        assert res["load_id"] is not None

    @pytest.mark.asyncio
    async def test_draft_generation_and_approval(self, mock_user):
        rec_id = uuid.uuid4()
        record = ExtractionRecord(
            id=rec_id,
            organization_id=mock_user.org_id,
            raw_text="Origin: Columbus, OH to Memphis, TN. Rate $1750.",
            extracted_data={
                "origin": {"city": "Columbus", "state": "OH"},
                "destination": {"city": "Memphis", "state": "TN"},
                "equipment": "dry_van",
                "rate_total_usd": 1750.0,
                "reference_numbers": ["LD-101"],
            },
            confidence_scores={"overall": 0.95},
            status="extracted",
        )

        db = AsyncMock()
        db.scalar.return_value = None
        exec_mock = MagicMock()
        exec_mock.scalars.return_value.first.return_value = record
        exec_mock.scalar.return_value = None
        db.execute.return_value = exec_mock

        # Generate drafts
        drafts_res = await generate_drafts_endpoint(extraction_id=rec_id, db=db, user=mock_user)
        assert "interest" in drafts_res["drafts"]
        assert "$1750" in drafts_res["drafts"]["interest"]

        # Approve interest draft
        approve_req = DraftApproveRequest(draft_key="interest", recipient_email="broker@test.com")
        approve_res = await approve_draft_endpoint(
            extraction_id=rec_id,
            payload=approve_req,
            db=db,
            user=mock_user,
        )
        assert approve_res["success"] is True
        assert approve_res["draft_key"] == "interest"
        assert record.draft_approved is True
