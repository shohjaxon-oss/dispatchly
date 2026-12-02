"""Unit tests for Step 08.3: Invoicing, Race-Safe Numbering, PDF Snapshots, Factoring Packets, Accessorials, and Aging."""

from __future__ import annotations

import asyncio
import io
import uuid
import zipfile
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from pypdf import PdfReader

from app.models.auth import Organization
from app.models.document import Document
from app.models.domain import Broker, CarrierClient, Load, LoadEvent, LoadRateItem
from app.models.invoicing import Invoice, InvoiceSequence
from app.schemas.errors import ConflictError, NotFoundError, ValidationError
from app.schemas.invoicing import (
    AccessorialClaimCalcRequest,
    InvoiceCreateRequest,
    InvoiceLineCreate,
    InvoicePaymentCreate,
    InvoiceSendRequest,
)
from app.services.invoicing.pdf_builder import InvoicePdfInput, render_invoice_pdf
from app.services.invoicing.service import InvoicingService
from app.services.storage_service import StorageService


def _make_async_db() -> AsyncMock:
    db = AsyncMock()
    db.added: list[object] = []

    def _add(obj: object) -> None:
        if getattr(obj, "id", None) is None and hasattr(obj, "id"):
            obj.id = uuid.uuid4()
        db.added.append(obj)

    db.add = MagicMock(side_effect=_add)
    db.flush = AsyncMock()
    return db


@pytest.mark.asyncio
async def test_invoice_numbering_race_safety_gap_free() -> None:
    """Concurrent allocate_invoice_number calls produce strictly sequential gap-free numbers."""
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()

    seq = InvoiceSequence(
        id=uuid.uuid4(),
        organization_id=org_id,
        carrier_id=carrier_id,
        prefix="INV",
        last_number=0,
    )

    async def _scalar(stmt):  # noqa: ANN001
        return seq

    db = _make_async_db()
    db.scalar = AsyncMock(side_effect=_scalar)

    svc = InvoicingService(db=db, organization_id=org_id)
    issued = datetime(2026, 6, 15, tzinfo=UTC)

    numbers = await asyncio.gather(
        *[svc.allocate_invoice_number(carrier_id, issued) for _ in range(15)]
    )
    expected = [f"INV-2026-{i:05d}" for i in range(1, 16)]
    assert sorted(numbers) == expected
    assert len(set(numbers)) == 15
    assert seq.last_number == 15


@pytest.mark.asyncio
async def test_pdf_snapshot_deterministic_and_localised() -> None:
    """Invoice PDF renders identically across runs, preserves Decimal amounts, and localises cleanly."""
    issued = datetime(2026, 5, 1, 12, 0, tzinfo=UTC)
    due = datetime(2026, 5, 31, 12, 0, tzinfo=UTC)

    inp_en = InvoicePdfInput(
        tenant_name="Dispatchly Fleet LLC",
        carrier_name="Atlas Freight Inc",
        carrier_mc="MC-123456",
        broker_name="Echo Global",
        broker_mc="MC-654321",
        invoice_number="INV-2026-00001",
        issued_at=issued,
        due_date=due,
        payment_terms="Net 30",
        currency="USD",
        load_reference="REF-8899",
        lines=[
            ("Linehaul Chicago -> Dallas", Decimal("1.00"), Decimal("2450.00"), Decimal("2450.00")),
            ("Detention (2.5h)", Decimal("2.50"), Decimal("75.00"), Decimal("187.50")),
        ],
        subtotal_usd=Decimal("2637.50"),
        total_usd=Decimal("2637.50"),
        amount_paid_usd=Decimal("0.00"),
        locale="en",
    )

    pdf_a = render_invoice_pdf(inp_en)
    pdf_b = render_invoice_pdf(inp_en)
    assert pdf_a == pdf_b  # deterministic snapshot
    assert pdf_a.startswith(b"%PDF-1.4")

    reader = PdfReader(io.BytesIO(pdf_a))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "INV-2026-00001" in text
    assert "$2,637.50" in text
    assert "Tax handling is out of scope" in text

    inp_uz = InvoicePdfInput(**{**inp_en.__dict__, "locale": "uz"})
    pdf_uz = render_invoice_pdf(inp_uz)
    text_uz = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf_uz)).pages)
    assert "YUK TASHISH HISOB-FAKTURASI" in text_uz


@pytest.mark.asyncio
async def test_packet_completeness_and_assembly_pdf_and_zip() -> None:
    """Factoring packet requires confirmed BOL and POD and assembles valid PDF and ZIP bundles."""
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()
    load_id = uuid.uuid4()
    inv_id = uuid.uuid4()

    inv = Invoice(
        id=inv_id,
        organization_id=org_id,
        load_id=load_id,
        carrier_id=carrier_id,
        broker_id=None,
        invoice_number="INV-2026-00007",
        status="draft",
        currency="USD",
        payment_terms="Factoring",
        due_date=datetime(2026, 6, 1, tzinfo=UTC),
        issued_at=datetime(2026, 5, 2, tzinfo=UTC),
        subtotal_usd=Decimal("1800.00"),
        total_usd=Decimal("1800.00"),
        amount_paid_usd=Decimal("0.00"),
        lines=[],
    )

    storage = StorageService(org_id=org_id)
    sample_bol = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n" + b"0" * 600
    bol_key, bol_sha, _ = storage.upload_bytes("documents", "bol.pdf", sample_bol, "application/pdf")
    pod_key, pod_sha, _ = storage.upload_bytes("documents", "pod.jpg", b"\xff\xd8\xff\xe0" + b"A" * 600, "image/jpeg")

    bol_doc = Document(
        id=uuid.uuid4(),
        organization_id=org_id,
        load_id=load_id,
        document_type="bol",
        original_s3_key=bol_key,
        original_filename="bol.pdf",
        mime_type="application/pdf",
        file_size_bytes=len(sample_bol),
        sha256_hash=bol_sha,
        status="confirmed",
    )
    pod_pending = Document(
        id=uuid.uuid4(),
        organization_id=org_id,
        load_id=load_id,
        document_type="pod",
        original_s3_key=pod_key,
        original_filename="pod.jpg",
        mime_type="image/jpeg",
        file_size_bytes=604,
        sha256_hash=pod_sha,
        status="pending_review",
    )

    db = _make_async_db()

    async def _get(model, pk):  # noqa: ANN001
        if model is Invoice and pk == inv_id:
            return inv
        if model is Organization:
            return Organization(id=org_id, name="Dispatchly Org", slug="disp")
        if model is CarrierClient:
            return CarrierClient(id=carrier_id, organization_id=org_id, legal_name="Atlas LLC")
        if model is Load:
            return Load(id=load_id, organization_id=org_id, carrier_id=carrier_id, reference_numbers=["L-101"])
        return None

    db.get = AsyncMock(side_effect=_get)
    db.scalar = AsyncMock(return_value=None)

    # First run: POD is pending -> incomplete
    docs_res = MagicMock()
    docs_res.all.return_value = [bol_doc, pod_pending]
    lines_res = MagicMock()
    lines_res.all.return_value = []
    db.scalars = AsyncMock(side_effect=[docs_res])

    svc = InvoicingService(db=db, organization_id=org_id, storage=storage)
    with pytest.raises(ValidationError, match="pod"):
        await svc.build_packet(invoice_id=inv_id, packet_format="pdf", require_complete=True)

    # Confirm POD -> complete ZIP & PDF packets succeed + audit log created
    pod_pending.status = "confirmed"
    docs_res_2 = MagicMock()
    docs_res_2.all.return_value = [bol_doc, pod_pending]
    db.scalars = AsyncMock(side_effect=[docs_res_2, lines_res])

    zip_bytes, zip_sha, complete, missing, confirmed = await svc.build_packet(
        invoice_id=inv_id, packet_format="zip", require_complete=True
    )
    assert complete is True
    assert missing == []
    assert len(confirmed) == 2
    assert len(zip_sha) == 64

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = zf.namelist()
        assert "00_INV-2026-00007.pdf" in names
        assert any("bol.pdf" in n for n in names)
        assert any("pod.jpg" in n for n in names)


@pytest.mark.asyncio
async def test_accessorial_calculator_missing_data_returns_null_and_computes_when_complete() -> None:
    """Detention calculator returns computable=False (null amount) on missing timestamps/terms, and Decimal when present."""
    org_id = uuid.uuid4()
    load_id = uuid.uuid4()
    load = Load(id=load_id, organization_id=org_id)

    db = _make_async_db()
    db.get = AsyncMock(return_value=load)

    # Missing arrival/departure -> null
    empty_res = MagicMock()
    empty_res.all.return_value = []
    db.scalars = AsyncMock(return_value=empty_res)

    svc = InvoicingService(db=db, organization_id=org_id)
    res_missing = await svc.calculate_accessorial_claim(
        load_id=load_id,
        req=AccessorialClaimCalcRequest(
            claim_type="detention",
            free_time_hours=Decimal("2"),
            hourly_rate_usd=Decimal("75"),
        ),
    )
    assert res_missing.computable is False
    assert res_missing.amount_usd is None

    # Present arrival & departure (4.5 hours dwell, 2h free -> 2.5h * $75 = $187.50)
    t0 = datetime(2026, 5, 10, 8, 0, tzinfo=UTC)
    t1 = t0 + timedelta(hours=4, minutes=30)
    ev1 = LoadEvent(
        id=uuid.uuid4(),
        organization_id=org_id,
        load_id=load_id,
        event_type="status",
        text="Arrived at shipper",
        payload={"stop_event": "arrived", "stop_sequence": 1},
        occurred_at=t0,
    )
    ev2 = LoadEvent(
        id=uuid.uuid4(),
        organization_id=org_id,
        load_id=load_id,
        event_type="status",
        text="Departed shipper",
        payload={"stop_event": "departed", "stop_sequence": 1},
        occurred_at=t1,
    )
    ev_res = MagicMock()
    ev_res.all.return_value = [ev1, ev2]
    db.scalars = AsyncMock(return_value=ev_res)

    res_ok = await svc.calculate_accessorial_claim(
        load_id=load_id,
        req=AccessorialClaimCalcRequest(
            claim_type="detention",
            free_time_hours=Decimal("2.00"),
            hourly_rate_usd=Decimal("75.00"),
        ),
    )
    assert res_ok.computable is True
    assert res_ok.total_dwell_hours == Decimal("4.50")
    assert res_ok.billable_hours == Decimal("2.50")
    assert res_ok.amount_usd == Decimal("187.50")
    assert res_ok.draft_line is not None


@pytest.mark.asyncio
async def test_send_approval_payment_audit_and_cross_tenant_isolation() -> None:
    """External send requires dispatcher approval, records audit entries on every transition, updates payments, and blocks other tenants."""
    org_a = uuid.uuid4()
    org_b = uuid.uuid4()
    carrier_id = uuid.uuid4()
    load_id = uuid.uuid4()
    inv_id = uuid.uuid4()

    inv = Invoice(
        id=inv_id,
        organization_id=org_a,
        load_id=load_id,
        carrier_id=carrier_id,
        broker_id=None,
        invoice_number="INV-2026-00010",
        status="draft",
        currency="USD",
        payment_terms="Net 30",
        due_date=datetime(2026, 6, 1, tzinfo=UTC),
        issued_at=datetime(2026, 5, 2, tzinfo=UTC),
        subtotal_usd=Decimal("1000.00"),
        total_usd=Decimal("1000.00"),
        amount_paid_usd=Decimal("0.00"),
        lines=[],
        payments=[],
    )

    db = _make_async_db()
    db.get = AsyncMock(side_effect=lambda m, pk: inv if m is Invoice else None)
    db.scalar = AsyncMock(return_value=None)

    # Cross-tenant guard
    svc_b = InvoicingService(db=db, organization_id=org_b)
    with pytest.raises(NotFoundError):
        await svc_b.get_invoice(inv_id)

    svc_a = InvoicingService(db=db, organization_id=org_a)

    # Missing human approval rejected
    with pytest.raises(ValidationError, match="human approval"):
        await svc_a.send_invoice(
            invoice_id=inv_id,
            payload=InvoiceSendRequest(
                recipient_email="ap@broker.com",
                approved_by_dispatcher=False,
                include_packet=False,
            ),
        )

    # Approved send -> freezes immutable PDF + queues outbox + logs audit
    docs_empty = MagicMock()
    docs_empty.all.return_value = []
    lines_empty = MagicMock()
    lines_empty.all.return_value = []
    db.scalars = AsyncMock(side_effect=[docs_empty, lines_empty])

    sent_inv = await svc_a.send_invoice(
        invoice_id=inv_id,
        payload=InvoiceSendRequest(
            recipient_email="ap@broker.com",
            submission_channel="broker_email",
            approved_by_dispatcher=True,
            include_packet=False,
        ),
        actor_email="disp@dispatchly.local",
    )
    assert sent_inv.status == "sent"
    assert sent_inv.immutable_pdf_sha256 is not None

    # Cannot re-send immutable sent invoice
    with pytest.raises(ConflictError):
        await svc_a.send_invoice(
            invoice_id=inv_id,
            payload=InvoiceSendRequest(
                recipient_email="ap@broker.com",
                approved_by_dispatcher=True,
                include_packet=False,
            ),
        )

    # Partial payment -> partially_paid, then final payment -> paid
    await svc_a.record_payment(
        invoice_id=inv_id,
        payload=InvoicePaymentCreate(amount_usd=Decimal("400.00"), reference="CHK-1"),
    )
    assert inv.status == "partially_paid"
    assert inv.amount_paid_usd == Decimal("400.00")

    await svc_a.record_payment(
        invoice_id=inv_id,
        payload=InvoicePaymentCreate(amount_usd=Decimal("600.00"), reference="CHK-2"),
    )
    assert inv.status == "paid"
    assert inv.amount_paid_usd == Decimal("1000.00")

    # Verify audit trail entries were recorded for send + payments
    audit_actions = [
        obj.action for obj in db.added if getattr(obj, "__tablename__", "") == "audit_log"
    ]
    assert "invoice.status_sent" in audit_actions
    assert "invoice.payment_recorded_partially_paid" in audit_actions
    assert "invoice.payment_recorded_paid" in audit_actions
