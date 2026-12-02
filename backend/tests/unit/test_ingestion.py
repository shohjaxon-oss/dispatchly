"""Unit Tests for Ingestion Pipeline (Step 04) with isolated mocks and fixtures."""

from __future__ import annotations

import base64
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.models.ingestion import InboundAddress, Message
from app.schemas.ingestion import (
    InboundAddressCreate,
    PasteMessageRequest,
    PostmarkInboundAttachment,
    PostmarkInboundWebhook,
)
from app.services.ingestion_service import IngestionService
from app.services.ocr_service import DocumentProcessingService, OcrProcessingError, TesseractOcrDriver
from app.services.storage_service import (
    StorageSecurityError,
    StorageService,
    detect_malicious_content,
    sanitize_html_to_text,
)


# ── Storage & Security Tests ──────────────────────────────────────────────────


def test_sanitize_html_to_text():
    dirty_html = """
    <html>
      <head><script>alert('xss');</script></head>
      <body>
        <h1>Rate Confirmation #9901</h1>
        <p>Pickup: <b>Chicago, IL</b></p>
        <p>Drop: <i>Dallas, TX</i></p>
        <img src="https://tracking.pixel/track.gif" />
      </body>
    </html>
    """
    clean = sanitize_html_to_text(dirty_html)
    assert "<script>" not in clean
    assert "alert" not in clean
    assert "<img" not in clean
    assert "Rate Confirmation #9901" in clean
    assert "Chicago, IL" in clean
    assert "Dallas, TX" in clean


def test_detect_malicious_content_path_traversal():
    bad, reason = detect_malicious_content(b"some content", "../../etc/passwd")
    assert bad is True
    assert "Path traversal" in str(reason)


def test_detect_malicious_content_eicar_virus():
    eicar_sig = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    bad, reason = detect_malicious_content(eicar_sig, "safe_document.pdf")
    assert bad is True
    assert "EICAR" in str(reason)


def test_detect_malicious_content_polyglot_zip_bomb():
    polyglot_bytes = b"PK\x03\x04\x14\x00\x00\x00some_archive_data"
    bad, reason = detect_malicious_content(polyglot_bytes, "invoice.pdf")
    assert bad is True
    assert "Polyglot" in str(reason)


def test_storage_tenant_isolation():
    org_1 = uuid.uuid4()
    org_2 = uuid.uuid4()
    storage_1 = StorageService(org_1)

    key_org_2 = f"{org_2}/attachments/file.pdf"
    with pytest.raises(StorageSecurityError):
        storage_1.generate_presigned_download_url(key_org_2)


# ── Document & OCR Processing Tests ───────────────────────────────────────────


def test_document_processor_fails_closed_on_invalid_bytes():
    driver = TesseractOcrDriver()
    processor = DocumentProcessingService(driver)

    with pytest.raises(OcrProcessingError):
        processor.extract_from_image(b"", "image/png")

    with pytest.raises(OcrProcessingError):
        processor.extract_from_image(b"not-a-valid-image-garbage", "image/png")


# ── Ingestion Service Mock Unit Tests ─────────────────────────────────────────


@pytest.mark.asyncio
async def test_inbound_address_lifecycle():
    org_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.add = MagicMock()

    svc = IngestionService(mock_db, org_id)

    # 1. Create address
    data = InboundAddressCreate(description="Primary Dispatch Email", daily_quota=100)
    addr = await svc.create_inbound_address(data)
    assert addr.is_active is True
    assert addr.token is not None
    assert addr.local_part.startswith("in-")
    mock_db.add.assert_called_with(addr)

    # 2. Rotate
    addr_obj = InboundAddress(
        id=uuid.uuid4(),
        organization_id=org_id,
        token="oldtoken12345678",
        local_part="in-oldtoken12345678",
        is_active=True,
    )
    mock_res = MagicMock()
    mock_res.scalar_one_or_none.return_value = addr_obj
    mock_db.execute.return_value = mock_res

    rotated = await svc.rotate_inbound_address(addr_obj.id)
    assert rotated.token != "oldtoken12345678"
    assert rotated.local_part.startswith("in-")

    # 3. Revoke
    await svc.revoke_inbound_address(addr_obj.id)
    assert addr_obj.is_active is False
    assert addr_obj.revoked_at is not None


@pytest.mark.asyncio
async def test_inbound_webhook_deduplication():
    org_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.add = MagicMock()

    svc = IngestionService(mock_db, org_id)

    # Existing message returned on dedupe check
    existing_msg = Message(
        id=uuid.uuid4(),
        organization_id=org_id,
        channel="email",
        status="new",
        stage="ready",
        content_hash="mockedhash123",
        sender="broker@tql.com",
        recipient="in-abcdef0123456789@in.yolbars.app",
        subject="Rate Con #404",
        clean_text="Rate: $2,500",
        snippet="Rate: $2,500",
    )
    existing_msg.attachments = []

    mock_addr = InboundAddress(
        id=uuid.uuid4(),
        organization_id=org_id,
        token="abcdef0123456789",
        local_part="in-abcdef0123456789",
        is_active=True,
        daily_quota=500,
        messages_count=10,
    )

    calls = 0

    def mock_exec(stmt: object, *args: object, **kwargs: object) -> MagicMock:
        nonlocal calls
        calls += 1
        res = MagicMock()
        if calls == 1:
            res.scalar_one_or_none.return_value = mock_addr
        else:
            res.scalar_one_or_none.return_value = existing_msg
        return res

    mock_db.execute.side_effect = mock_exec

    sample_pdf_b64 = base64.b64encode(b"%PDF-1.4 mock pdf").decode("utf-8")
    webhook_payload = PostmarkInboundWebhook(
        From="broker@tql.com",
        To="Carrier Inbound <in-abcdef0123456789@in.yolbars.app>",
        Subject="Rate Con #404",
        TextBody="Rate: $2,500",
        MessageID="msg-id-1234",
        Attachments=[
            PostmarkInboundAttachment(
                Name="RateCon.pdf",
                Content=sample_pdf_b64,
                ContentType="application/pdf",
                ContentLength=len(sample_pdf_b64),
            )
        ],
    )

    msg, is_dup = await svc.process_inbound_webhook(webhook_payload)
    assert is_dup is True
    assert msg.id == existing_msg.id


@pytest.mark.asyncio
async def test_paste_message_creation():
    org_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_db.add = MagicMock()

    created_msg = Message(
        id=uuid.uuid4(),
        organization_id=org_id,
        channel="paste",
        status="new",
        stage="ready_for_extraction",
        content_hash="samplehash",
        sender="dispatcher@yolbars.app",
        recipient="inbound@yolbars.internal",
        subject="Spot Load Posting",
        clean_text="Pickup: Detroit, MI. Rate: $3,200",
        snippet="Pickup: Detroit, MI. Rate: $3,200",
    )
    created_msg.attachments = []
    created_msg.jobs = []

    mock_res = MagicMock()
    mock_res.scalar_one_or_none.return_value = created_msg
    mock_db.execute.return_value = mock_res

    svc = IngestionService(mock_db, org_id)
    req = PasteMessageRequest(
        subject="Spot Load Posting",
        content="Pickup: Detroit, MI. Rate: $3,200",
    )
    msg = await svc.create_pasted_message(req)

    assert msg.channel == "paste"
    assert msg.subject == "Spot Load Posting"
    assert "Detroit, MI" in msg.clean_text
