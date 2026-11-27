"""Unit tests for Load Document Management & Invoicing Guard (Step 07)."""

from __future__ import annotations

import hashlib
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.core.state_machine import InvalidTransitionError, LoadStateMachine
from app.models.document import Document
from app.models.domain import Load
from app.schemas.errors import ConflictError, ValidationError
from app.services.document_service import DocumentService


@pytest.fixture
def org_id():
    return uuid.uuid4()


@pytest.fixture
def load_id():
    return uuid.uuid4()


@pytest.fixture
def reviewer_id():
    return uuid.uuid4()


@pytest.mark.asyncio
async def test_document_upload_success(org_id, load_id):
    """Uploading a valid document creates a Document record and timeline event."""
    load = MagicMock(spec=Load)
    load.id = load_id
    load.organization_id = org_id
    load.deleted_at = None

    db = AsyncMock()
    db.get.return_value = load

    # Deduplication check returns None
    exec_dup_mock = MagicMock()
    exec_dup_mock.scalar_one_or_none.return_value = None
    db.execute.return_value = exec_dup_mock

    content = b"%PDF-1.4 " + b"X" * 1024  # > 500 bytes
    svc = DocumentService(db=db, organization_id=org_id)
    svc.storage = MagicMock()
    import hashlib
    svc.storage.upload_bytes.return_value = (
        "documents/test.pdf",
        hashlib.sha256(content).hexdigest(),
        len(content),
    )

    doc = await svc.upload_document(
        load_id=load_id,
        document_type="bol",
        filename="BOL_Shipper_Signed.pdf",
        content=content,
        mime_type="application/pdf",
    )

    assert doc.document_type == "bol"
    assert doc.status == "pending_review"
    assert len(doc.sha256_hash) == 64
    assert doc.file_size_bytes == len(content)


@pytest.mark.asyncio
async def test_document_upload_rejects_tiny_corrupt_files(org_id, load_id):
    """Quality check: rejects tiny or corrupt files (< 500 bytes) with ValidationError."""
    load = MagicMock(spec=Load)
    load.id = load_id
    load.organization_id = org_id
    load.deleted_at = None

    db = AsyncMock()
    db.get.return_value = load

    svc = DocumentService(db=db, organization_id=org_id)
    tiny_content = b"corrupt"  # 7 bytes

    with pytest.raises(ValidationError, match="too small or corrupt"):
        await svc.upload_document(
            load_id=load_id,
            document_type="pod",
            filename="tiny.jpg",
            content=tiny_content,
            mime_type="image/jpeg",
        )


@pytest.mark.asyncio
async def test_document_upload_rejects_duplicate_files(org_id, load_id):
    """Deduplication: rejects uploading the exact same document twice for a load with ConflictError."""
    load = MagicMock(spec=Load)
    load.id = load_id
    load.organization_id = org_id
    load.deleted_at = None

    db = AsyncMock()
    db.get.return_value = load

    # Deduplication check returns an existing document!
    existing_doc = MagicMock(spec=Document)
    exec_dup_mock = MagicMock()
    exec_dup_mock.scalar_one_or_none.return_value = existing_doc
    db.execute.return_value = exec_dup_mock

    svc = DocumentService(db=db, organization_id=org_id)
    svc.storage = MagicMock()
    content = b"%PDF-1.4 " + b"Y" * 1024
    svc.storage.upload_bytes.return_value = (
        "documents/dup.pdf",
        hashlib.sha256(content).hexdigest(),
        len(content),
    )

    with pytest.raises(ConflictError, match="Identical document"):
        await svc.upload_document(
            load_id=load_id,
            document_type="pod",
            filename="duplicate.pdf",
            content=content,
            mime_type="application/pdf",
        )


@pytest.mark.asyncio
async def test_document_confirm_and_reject_lifecycle(org_id, reviewer_id):
    """Dispatcher review: confirm and reject actions properly update status and notes."""
    doc_id = uuid.uuid4()
    doc = MagicMock(spec=Document)
    doc.id = doc_id
    doc.load_id = uuid.uuid4()
    doc.organization_id = org_id
    doc.deleted_at = None
    doc.document_type = "pod"
    doc.original_filename = "POD_receiver.pdf"

    db = AsyncMock()
    db.get.return_value = doc

    svc = DocumentService(db=db, organization_id=org_id)

    # Confirm
    confirmed = await svc.confirm_document(doc_id, reviewer_id, "Receiver signature verified")
    assert confirmed.status == "confirmed"
    assert confirmed.reviewer_id == reviewer_id
    assert confirmed.reviewer_notes == "Receiver signature verified"

    # Reject
    rejected = await svc.reject_document(doc_id, reviewer_id, "Signature unreadable / blurry")
    assert rejected.status == "rejected"
    assert rejected.reviewer_notes == "Signature unreadable / blurry"


def test_invoicing_guard_blocks_without_required_documents():
    """State machine prevents transition to 'invoiced' if confirmed BOL and POD are missing."""
    # Attempting to invoice without required documents must raise InvalidTransitionError
    with pytest.raises(InvalidTransitionError, match="Cannot mark load as invoiced without required confirmed documents"):
        LoadStateMachine.validate_transition(
            current_status="delivered",
            target_status="invoiced",
            has_required_documents=False,
        )

    # Transition succeeds when required documents are confirmed
    LoadStateMachine.validate_transition(
        current_status="delivered",
        target_status="invoiced",
        has_required_documents=True,
    )
