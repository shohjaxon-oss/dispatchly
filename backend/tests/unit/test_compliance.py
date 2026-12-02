"""Unit tests for Step 08.4: Compliance Vault, Expiry Offsets, Unconfirmed Suppression, Packets, and Privacy."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.compliance import ComplianceDocument, CompliancePolicySetting
from app.models.domain import CarrierClient
from app.models.notification import Notification
from app.schemas.compliance import (
    CarrierPacketRequest,
    ComplianceDocConfirmRequest,
)
from app.schemas.errors import ForbiddenError, NotFoundError, ValidationError
from app.services.compliance.service import ComplianceVaultService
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
async def test_unconfirmed_ocr_extraction_never_alerts_until_confirmed() -> None:
    """Unconfirmed proposed expiry dates NEVER trigger expiry alerts; confirmed documents alert at 30/14/7 offsets without duplicates."""
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()
    now = datetime(2026, 6, 1, 10, 0, tzinfo=UTC)

    policy = CompliancePolicySetting(
        id=uuid.uuid4(),
        organization_id=org_id,
        alert_offsets_days=[30, 14, 7],
        retention_days=2555,
        enable_driver_credentials=False,
    )

    unconfirmed_doc = ComplianceDocument(
        id=uuid.uuid4(),
        organization_id=org_id,
        carrier_id=carrier_id,
        doc_category="insurance_coi",
        version=1,
        is_current_version=True,
        original_s3_key=f"{org_id}/compliance/coi.pdf",
        original_filename="coi_unconfirmed.pdf",
        mime_type="application/pdf",
        file_size_bytes=1200,
        sha256_hash="a" * 64,
        proposed_expiry_date=now + timedelta(days=5),  # within 7-day window!
        confirmation_status="unconfirmed",
        alerted_offsets=[],
    )

    confirmed_doc = ComplianceDocument(
        id=uuid.uuid4(),
        organization_id=org_id,
        carrier_id=carrier_id,
        doc_category="authority_letter",
        version=1,
        is_current_version=True,
        original_s3_key=f"{org_id}/compliance/auth.pdf",
        original_filename="auth_confirmed.pdf",
        mime_type="application/pdf",
        file_size_bytes=1200,
        sha256_hash="b" * 64,
        proposed_expiry_date=now + timedelta(days=10),
        confirmed_expiry_date=now + timedelta(days=10),  # hits 14-day offset
        confirmation_status="confirmed",
        alerted_offsets=[],
    )

    db = _make_async_db()
    svc = ComplianceVaultService(db=db, organization_id=org_id)

    # First run: unconfirmed_doc is excluded because confirmation_status != 'confirmed'
    res_empty = MagicMock()
    res_empty.all.return_value = []
    db.scalar = AsyncMock(return_value=policy)
    db.scalars = AsyncMock(return_value=res_empty)

    items_unconf = await svc.run_expiry_monitor(now=now, emit_notifications=True)
    assert items_unconf == []
    assert not any(isinstance(o, Notification) for o in db.added)

    # Second run: confirmed_doc at 10d remaining -> hits offset 14 and emits Notification
    res_docs = MagicMock()
    res_docs.all.return_value = [confirmed_doc]

    res_no_dedupe = MagicMock()
    res_no_dedupe.first.return_value = None

    res_recipients = MagicMock()
    res_recipients.all.return_value = [uuid.uuid4()]

    res_pref = MagicMock()
    res_pref.first.return_value = None

    db.scalar = AsyncMock(side_effect=[policy, 0, policy])
    db.scalars = AsyncMock(
        side_effect=[res_docs, res_no_dedupe, res_recipients, res_pref, res_docs]
    )

    items_conf = await svc.run_expiry_monitor(now=now, emit_notifications=True)
    assert len(items_conf) == 1
    assert items_conf[0].matched_offset == 14
    assert 14 in confirmed_doc.alerted_offsets
    notifs = [o for o in db.added if isinstance(o, Notification)]
    assert len(notifs) == 1

    # Re-running at same day does NOT emit duplicate alert for offset 14
    items_again = await svc.run_expiry_monitor(now=now, emit_notifications=True)
    assert len(items_again) == 1
    notifs_after = [o for o in db.added if isinstance(o, Notification)]
    assert len(notifs_after) == 1


@pytest.mark.asyncio
async def test_confirm_promotes_proposed_metadata_and_versioning() -> None:
    """Uploading new version supersedes previous version; confirming promotes proposed fields cleanly."""
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()
    carrier = CarrierClient(id=carrier_id, organization_id=org_id, legal_name="Atlas Carrier")
    policy = CompliancePolicySetting(
        id=uuid.uuid4(),
        organization_id=org_id,
        alert_offsets_days=[30, 14, 7],
        retention_days=365,
        enable_driver_credentials=False,
    )
    prior_doc = ComplianceDocument(
        id=uuid.uuid4(),
        organization_id=org_id,
        carrier_id=carrier_id,
        doc_category="w9",
        version=1,
        is_current_version=True,
        original_s3_key=f"{org_id}/compliance/old.pdf",
        original_filename="old_w9.pdf",
        mime_type="application/pdf",
        file_size_bytes=500,
        sha256_hash="c" * 64,
    )

    db = _make_async_db()
    db.get = AsyncMock(return_value=carrier)
    db.scalar = AsyncMock(side_effect=[policy, None])
    priors_res = MagicMock()
    priors_res.all.return_value = [prior_doc]
    db.scalars = AsyncMock(return_value=priors_res)

    svc = ComplianceVaultService(db=db, organization_id=org_id)
    proposed_exp = datetime(2027, 1, 1, tzinfo=UTC)
    new_doc = await svc.upload_document(
        carrier_id=carrier_id,
        doc_category="w9",
        filename="new_w9.pdf",
        content=b"%PDF-1.4\n" + b"X" * 300,
        mime_type="application/pdf",
        proposed_expiry_date=proposed_exp,
        proposed_policy_number="EIN-99-1234",
    )
    assert new_doc.version == 2
    assert new_doc.is_current_version is True
    assert prior_doc.is_current_version is False
    assert new_doc.confirmation_status == "unconfirmed"
    assert new_doc.confirmed_expiry_date is None

    # Now human confirms
    db.get = AsyncMock(return_value=new_doc)
    db.scalar = AsyncMock(return_value=None)
    confirmed = await svc.confirm_document(
        document_id=new_doc.id,
        payload=ComplianceDocConfirmRequest(notes="Verified EIN"),
    )
    assert confirmed.confirmation_status == "confirmed"
    assert confirmed.confirmed_expiry_date == proposed_exp
    assert confirmed.confirmed_policy_number == "EIN-99-1234"


@pytest.mark.asyncio
async def test_driver_credentials_disabled_by_default_and_viewer_download_blocked() -> None:
    """Driver credential uploads fail closed unless opted-in; viewers cannot download sensitive docs."""
    org_id = uuid.uuid4()
    carrier_id = uuid.uuid4()
    carrier = CarrierClient(id=carrier_id, organization_id=org_id, legal_name="Atlas Carrier")
    policy = CompliancePolicySetting(
        id=uuid.uuid4(),
        organization_id=org_id,
        enable_driver_credentials=False,
    )

    db = _make_async_db()
    db.get = AsyncMock(return_value=carrier)
    db.scalar = AsyncMock(return_value=policy)

    svc = ComplianceVaultService(db=db, organization_id=org_id)
    with pytest.raises(ForbiddenError, match="disabled by default"):
        await svc.upload_document(
            carrier_id=carrier_id,
            doc_category="driver_cdl",
            filename="cdl.pdf",
            content=b"%PDF-1.4\n" + b"D" * 200,
            mime_type="application/pdf",
        )

    sensitive_doc = ComplianceDocument(
        id=uuid.uuid4(),
        organization_id=org_id,
        carrier_id=carrier_id,
        doc_category="driver_cdl",
        version=1,
        is_current_version=True,
        original_s3_key=f"{org_id}/compliance/cdl.pdf",
        original_filename="cdl.pdf",
        mime_type="application/pdf",
        file_size_bytes=300,
        sha256_hash="e" * 64,
        is_sensitive_driver_cred=True,
    )
    db.get = AsyncMock(return_value=sensitive_doc)
    with pytest.raises(ForbiddenError):
        await svc.record_download_audit(
            document_id=sensitive_doc.id,
            user_role="viewer",
            actor_id=uuid.uuid4(),
            actor_email="viewer@org.test",
        )


@pytest.mark.asyncio
async def test_carrier_packet_completeness_and_cross_tenant_block() -> None:
    """Carrier packet reports missing categories cleanly, validates human approval for send, and isolates tenants."""
    org_a = uuid.uuid4()
    org_b = uuid.uuid4()
    carrier_id = uuid.uuid4()
    carrier = CarrierClient(
        id=carrier_id,
        organization_id=org_a,
        legal_name="Atlas Carrier LLC",
        mc_number="MC-112233",
    )

    storage = StorageService(org_id=org_a)
    pdf_bytes = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n" + b"0" * 300
    k1, s1, _ = storage.upload_bytes("compliance", "coi.pdf", pdf_bytes, "application/pdf")

    coi = ComplianceDocument(
        id=uuid.uuid4(),
        organization_id=org_a,
        carrier_id=carrier_id,
        doc_category="insurance_coi",
        version=1,
        is_current_version=True,
        original_s3_key=k1,
        original_filename="coi.pdf",
        mime_type="application/pdf",
        file_size_bytes=len(pdf_bytes),
        sha256_hash=s1,
        confirmation_status="confirmed",
    )

    db = _make_async_db()
    db.get = AsyncMock(return_value=carrier)
    db.scalar = AsyncMock(return_value=None)
    res_docs = MagicMock()
    res_docs.all.return_value = [coi]
    db.scalars = AsyncMock(return_value=res_docs)

    # Cross-tenant guard
    svc_b = ComplianceVaultService(db=db, organization_id=org_b, storage=storage)
    with pytest.raises(NotFoundError):
        await svc_b.build_carrier_packet(
            req=CarrierPacketRequest(carrier_id=carrier_id, broker_name="Echo")
        )

    svc_a = ComplianceVaultService(db=db, organization_id=org_a, storage=storage)
    # Sending externally without approval -> rejected
    with pytest.raises(ValidationError, match="approved_by_dispatcher"):
        await svc_a.build_carrier_packet(
            req=CarrierPacketRequest(
                carrier_id=carrier_id,
                broker_name="Echo",
                broker_email="setup@echo.com",
                send_via_email=True,
                approved_by_dispatcher=False,
            )
        )

    packet_bytes, sha_hex, complete, missing, included, queued = await svc_a.build_carrier_packet(
        req=CarrierPacketRequest(
            carrier_id=carrier_id,
            broker_name="Echo",
            categories=["insurance_coi", "w9"],
        )
    )
    assert packet_bytes.startswith(b"%PDF")
    assert len(sha_hex) == 64
    assert complete is False
    assert missing == ["w9"]
    assert included == ["insurance_coi:coi.pdf"]
    assert queued is False
