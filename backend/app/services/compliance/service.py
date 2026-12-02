"""Carrier Compliance Vault, Expiry Monitoring, Carrier Packets, and FMCSA Re-checks (Step 08.4)."""

from __future__ import annotations

import hashlib
import io
import uuid
from datetime import UTC, datetime, timedelta

from pypdf import PdfReader, PdfWriter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.fmcsa.client import FMCSAClient, FMCSAClientError, MockFMCSAClient
from app.models.compliance import (
    DRIVER_CREDENTIAL_CATEGORIES,
    ComplianceDocument,
    CompliancePolicySetting,
)
from app.models.domain import CarrierClient
from app.schemas.compliance import (
    CarrierMonitorCheckResponse,
    CarrierPacketRequest,
    ComplianceDocConfirmRequest,
    CompliancePolicyUpdate,
    ExpiringItemResponse,
)
from app.schemas.errors import ForbiddenError, NotFoundError, ValidationError
from app.services.audit_service import AuditService
from app.services.invoicing.pdf_builder import build_text_pdf
from app.services.notification.service import NotificationService
from app.services.outbox_service import OutboxService
from app.services.storage_service import StorageSecurityError, StorageService

DRIVER_PRIVACY_DISCLOSURE = (
    "SENSITIVE DRIVER CREDENTIAL: Stored strictly when tenant opt-in is enabled for DOT/safety "
    "audit compliance, encrypted at rest, role-restricted, and subject to configured retention."
)


class ComplianceVaultService:
    """Manages versioned compliance documents, human confirmation, expiry alerts, and onboarding packets."""

    def __init__(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        storage: StorageService | None = None,
        fmcsa_client: FMCSAClient | None = None,
    ) -> None:
        self.db = db
        self.org_id = organization_id
        self.storage = storage or StorageService(org_id=organization_id)
        self.audit = AuditService(db)
        self.fmcsa_client = fmcsa_client or MockFMCSAClient()

    async def get_or_init_policy(self) -> CompliancePolicySetting:
        stmt = select(CompliancePolicySetting).where(
            CompliancePolicySetting.organization_id == self.org_id
        )
        policy = await self.db.scalar(stmt)
        if policy is None:
            policy = CompliancePolicySetting(
                organization_id=self.org_id,
                alert_offsets_days=[30, 14, 7],
                retention_days=2555,
                enable_driver_credentials=False,
                fmcsa_recheck_interval_hours=24,
            )
            self.db.add(policy)
            await self.db.flush()
        return policy

    async def update_policy(
        self,
        payload: CompliancePolicyUpdate,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> CompliancePolicySetting:
        policy = await self.get_or_init_policy()
        cleaned_offsets = sorted({int(d) for d in payload.alert_offsets_days if int(d) >= 0}, reverse=True)
        policy.alert_offsets_days = cleaned_offsets or [30, 14, 7]
        policy.retention_days = payload.retention_days
        policy.enable_driver_credentials = payload.enable_driver_credentials
        policy.fmcsa_recheck_interval_hours = payload.fmcsa_recheck_interval_hours
        policy.updated_at_policy = datetime.now(UTC)
        await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action="compliance.policy_updated",
            resource_type="compliance_policy",
            resource_id=str(policy.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "alert_offsets_days": policy.alert_offsets_days,
                "enable_driver_credentials": policy.enable_driver_credentials,
                "retention_days": policy.retention_days,
            },
        )
        return policy

    async def upload_document(
        self,
        *,
        carrier_id: uuid.UUID,
        doc_category: str,
        filename: str,
        content: bytes,
        mime_type: str,
        driver_id: uuid.UUID | None = None,
        proposed_expiry_date: datetime | None = None,
        proposed_policy_number: str | None = None,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> ComplianceDocument:
        """Upload a versioned compliance doc. OCR/LLM fields remain unconfirmed until human sign-off."""
        carrier = await self.db.get(CarrierClient, carrier_id)
        if not carrier or carrier.organization_id != self.org_id or carrier.deleted_at is not None:
            raise NotFoundError(f"Carrier {carrier_id} not found")

        policy = await self.get_or_init_policy()
        is_driver_cred = doc_category in DRIVER_CREDENTIAL_CATEGORIES
        if is_driver_cred and not policy.enable_driver_credentials:
            raise ForbiddenError(
                "Driver credential tracking is disabled by default for privacy. "
                "Enable 'enable_driver_credentials' in compliance policy first."
            )

        if len(content) < 100:
            raise ValidationError("Compliance document file appears empty or corrupt (<100 bytes).")

        try:
            s3_key, sha256_hex, size_bytes = self.storage.upload_bytes(
                folder="compliance",
                filename=filename,
                data=content,
                content_type=mime_type,
            )
        except StorageSecurityError as err:
            raise ValidationError(str(err)) from err

        # Mark prior versions for this (carrier_id, doc_category, driver_id) non-current
        prior_stmt = select(ComplianceDocument).where(
            ComplianceDocument.organization_id == self.org_id,
            ComplianceDocument.carrier_id == carrier_id,
            ComplianceDocument.doc_category == doc_category,
            ComplianceDocument.deleted_at.is_(None),
        )
        if driver_id:
            prior_stmt = prior_stmt.where(ComplianceDocument.driver_id == driver_id)
        priors = list((await self.db.scalars(prior_stmt)).all())
        next_version = 1
        for p in priors:
            p.is_current_version = False
            next_version = max(next_version, p.version + 1)

        retention_until = datetime.now(UTC) + timedelta(days=policy.retention_days)
        doc = ComplianceDocument(
            organization_id=self.org_id,
            carrier_id=carrier_id,
            driver_id=driver_id,
            doc_category=doc_category,
            version=next_version,
            is_current_version=True,
            original_s3_key=s3_key,
            original_filename=filename,
            mime_type=mime_type,
            file_size_bytes=size_bytes,
            sha256_hash=sha256_hex,
            proposed_expiry_date=proposed_expiry_date,
            proposed_policy_number=proposed_policy_number,
            confirmation_status="unconfirmed",
            is_sensitive_driver_cred=is_driver_cred,
            privacy_notice=DRIVER_PRIVACY_DISCLOSURE if is_driver_cred else None,
            retention_until=retention_until,
            uploaded_by=actor_id,
        )
        self.db.add(doc)
        await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action="compliance.document_uploaded",
            resource_type="compliance_document",
            resource_id=str(doc.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "carrier_id": str(carrier_id),
                "doc_category": doc_category,
                "version": next_version,
                "is_sensitive_driver_cred": is_driver_cred,
            },
        )
        return doc

    async def confirm_document(
        self,
        *,
        document_id: uuid.UUID,
        payload: ComplianceDocConfirmRequest,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> ComplianceDocument:
        """Human confirmation promotes proposed expiry/policy fields to authoritative state."""
        doc = await self.db.get(ComplianceDocument, document_id)
        if not doc or doc.organization_id != self.org_id or doc.deleted_at is not None:
            raise NotFoundError(f"Compliance document {document_id} not found")

        doc.confirmed_expiry_date = (
            payload.confirmed_expiry_date
            if payload.confirmed_expiry_date is not None
            else doc.proposed_expiry_date
        )
        doc.confirmed_policy_number = (
            payload.confirmed_policy_number
            if payload.confirmed_policy_number is not None
            else doc.proposed_policy_number
        )
        doc.confirmation_status = "confirmed"
        doc.confirmed_by = actor_id
        doc.confirmed_at = datetime.now(UTC)
        if payload.notes:
            doc.notes = payload.notes
        await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action="compliance.document_confirmed",
            resource_type="compliance_document",
            resource_id=str(doc.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "confirmed_expiry_date": (
                    doc.confirmed_expiry_date.isoformat() if doc.confirmed_expiry_date else None
                ),
                "confirmed_policy_number": doc.confirmed_policy_number,
            },
        )
        return doc

    async def list_documents(
        self,
        *,
        carrier_id: uuid.UUID | None = None,
        user_role: str = "dispatcher",
        include_historical: bool = False,
    ) -> list[ComplianceDocument]:
        stmt = select(ComplianceDocument).where(
            ComplianceDocument.organization_id == self.org_id,
            ComplianceDocument.deleted_at.is_(None),
        )
        if carrier_id:
            stmt = stmt.where(ComplianceDocument.carrier_id == carrier_id)
        if not include_historical:
            stmt = stmt.where(ComplianceDocument.is_current_version.is_(True))
        # Viewers cannot access sensitive driver credentials
        if user_role == "viewer":
            stmt = stmt.where(ComplianceDocument.is_sensitive_driver_cred.is_(False))
        docs = list((await self.db.scalars(stmt)).all())
        return docs

    async def record_download_audit(
        self,
        *,
        document_id: uuid.UUID,
        user_role: str,
        actor_id: uuid.UUID | None,
        actor_email: str | None,
    ) -> ComplianceDocument:
        doc = await self.db.get(ComplianceDocument, document_id)
        if not doc or doc.organization_id != self.org_id or doc.deleted_at is not None:
            raise NotFoundError(f"Compliance document {document_id} not found")
        if doc.is_sensitive_driver_cred and user_role == "viewer":
            raise ForbiddenError("Viewers cannot download sensitive driver credentials.")

        await self.audit.log_action(
            organization_id=self.org_id,
            action="compliance.document_downloaded",
            resource_type="compliance_document",
            resource_id=str(doc.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={"doc_category": doc.doc_category, "carrier_id": str(doc.carrier_id)},
        )
        return doc

    async def run_expiry_monitor(
        self,
        *,
        now: datetime | None = None,
        emit_notifications: bool = True,
    ) -> list[ExpiringItemResponse]:
        """Evaluate ONLY human-confirmed compliance documents against configured day offsets.

        Unconfirmed OCR/LLM extractions NEVER trigger authoritative expiry alerts.
        """
        ref_now = now or datetime.now(UTC)
        policy = await self.get_or_init_policy()
        offsets = sorted({int(d) for d in (policy.alert_offsets_days or [30, 14, 7])}, reverse=True)

        stmt = select(ComplianceDocument).where(
            ComplianceDocument.organization_id == self.org_id,
            ComplianceDocument.deleted_at.is_(None),
            ComplianceDocument.is_current_version.is_(True),
            ComplianceDocument.confirmation_status == "confirmed",
            ComplianceDocument.confirmed_expiry_date.is_not(None),
        )
        docs = list((await self.db.scalars(stmt)).all())

        expiring: list[ExpiringItemResponse] = []
        notif_svc = NotificationService(self.db)

        for doc in docs:
            exp_dt = doc.confirmed_expiry_date
            if exp_dt is None:
                continue
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=UTC)
            days_rem = (exp_dt.date() - ref_now.date()).days

            # Match tightest offset >= days_rem (or expired <= 0)
            matched_offset: int | None = None
            for off in sorted(offsets):
                if days_rem <= off:
                    matched_offset = off
                    break

            if matched_offset is None:
                continue

            expiring.append(
                ExpiringItemResponse(
                    document_id=doc.id,
                    carrier_id=doc.carrier_id,
                    doc_category=doc.doc_category,
                    original_filename=doc.original_filename,
                    confirmed_expiry_date=exp_dt,
                    days_remaining=days_rem,
                    matched_offset=matched_offset,
                )
            )

            already_alerted = set(doc.alerted_offsets or [])
            if emit_notifications and matched_offset not in already_alerted:
                await notif_svc.emit_event(
                    event_type="document_missing_or_expiring",
                    organization_id=self.org_id,
                    title=f"Compliance {doc.doc_category} expiring in {days_rem}d",
                    body=(
                        f"Confirmed document '{doc.original_filename}' expires on "
                        f"{exp_dt.strftime('%Y-%m-%d')} ({days_rem} day(s) remaining)."
                    ),
                    resource_id=str(doc.id),
                    state=f"offset_{matched_offset}",
                    payload={
                        "carrier_id": str(doc.carrier_id),
                        "doc_category": doc.doc_category,
                        "days_remaining": days_rem,
                        "offset": matched_offset,
                    },
                )
                doc.alerted_offsets = sorted([*already_alerted, matched_offset])

        await self.db.flush()
        return expiring

    async def build_carrier_packet(
        self,
        *,
        req: CarrierPacketRequest,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> tuple[bytes, str, bool, list[str], list[str], bool]:
        """Assemble broker onboarding packet from confirmed carrier documents into one PDF."""
        if req.send_via_email and not req.approved_by_dispatcher:
            raise ValidationError(
                "Sending a carrier onboarding packet externally requires approved_by_dispatcher=true."
            )

        carrier = await self.db.get(CarrierClient, req.carrier_id)
        if not carrier or carrier.organization_id != self.org_id or carrier.deleted_at is not None:
            raise NotFoundError(f"Carrier {req.carrier_id} not found")

        stmt = select(ComplianceDocument).where(
            ComplianceDocument.organization_id == self.org_id,
            ComplianceDocument.carrier_id == req.carrier_id,
            ComplianceDocument.deleted_at.is_(None),
            ComplianceDocument.is_current_version.is_(True),
            ComplianceDocument.confirmation_status == "confirmed",
        )
        docs = list((await self.db.scalars(stmt)).all())
        by_cat = {d.doc_category: d for d in docs}

        missing = [cat for cat in req.categories if cat not in by_cat]
        included_docs = [by_cat[cat] for cat in req.categories if cat in by_cat]
        included_names = [f"{d.doc_category}:{d.original_filename}" for d in included_docs]

        cover_pdf = build_text_pdf(
            [
                (16, "CARRIER ONBOARDING PACKET"),
                (11, f"Carrier: {carrier.legal_name}"),
                (10, f"MC#: {carrier.mc_number or 'N/A'} | DOT#: {carrier.dot_number or 'N/A'}"),
                (10, f"Prepared For Broker: {req.broker_name}"),
                (10, f"Generated At: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}"),
                (10, f"Included Confirmed Documents ({len(included_docs)}):"),
                *[(10, f"  - {name}") for name in included_names],
                *(
                    [(10, f"Missing Required Categories: {', '.join(missing)}")]
                    if missing
                    else []
                ),
            ],
            title="Carrier Onboarding Packet",
        )

        writer = PdfWriter()
        for p in PdfReader(io.BytesIO(cover_pdf)).pages:
            writer.add_page(p)

        for d in included_docs:
            raw = self.storage.download_bytes(d.original_s3_key)
            if raw and raw.lstrip().startswith(b"%PDF"):
                try:
                    for p in PdfReader(io.BytesIO(raw)).pages:
                        writer.add_page(p)
                    continue
                except Exception:
                    pass
            stub = build_text_pdf(
                [
                    (13, f"CONFIRMED COMPLIANCE DOCUMENT: {d.doc_category.upper()}"),
                    (10, f"Filename: {d.original_filename}"),
                    (10, f"Policy/Ref: {d.confirmed_policy_number or 'N/A'}"),
                    (
                        10,
                        f"Confirmed Expiry: {d.confirmed_expiry_date.strftime('%Y-%m-%d') if d.confirmed_expiry_date else 'N/A'}",
                    ),
                    (10, f"SHA-256: {d.sha256_hash}"),
                ]
            )
            for p in PdfReader(io.BytesIO(stub)).pages:
                writer.add_page(p)

        out = io.BytesIO()
        writer.write(out)
        packet_bytes = out.getvalue()
        sha256_hex = hashlib.sha256(packet_bytes).hexdigest()

        queued = False
        if req.send_via_email and req.broker_email and not missing:
            await OutboxService(self.db).record_event(
                organization_id=self.org_id,
                event_type="compliance.carrier_packet_send",
                aggregate_type="carrier_client",
                aggregate_id=str(carrier.id),
                payload={
                    "carrier_id": str(carrier.id),
                    "broker_name": req.broker_name,
                    "broker_email": req.broker_email,
                    "packet_sha256": sha256_hex,
                },
            )
            queued = True

        await self.audit.log_action(
            organization_id=self.org_id,
            action="compliance.carrier_packet_built",
            resource_type="carrier_client",
            resource_id=str(carrier.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "complete": len(missing) == 0,
                "missing": missing,
                "sha256": sha256_hex,
                "queued_for_delivery": queued,
            },
        )
        return packet_bytes, sha256_hex, len(missing) == 0, missing, included_names, queued

    async def monitor_carriers_fmcsa(self) -> list[CarrierMonitorCheckResponse]:
        """Periodically re-check tenant's own carriers against FMCSA and alert on changes."""
        stmt = select(CarrierClient).where(
            CarrierClient.organization_id == self.org_id,
            CarrierClient.deleted_at.is_(None),
            CarrierClient.is_active.is_(True),
        )
        carriers = list((await self.db.scalars(stmt)).all())
        notif_svc = NotificationService(self.db)
        results: list[CarrierMonitorCheckResponse] = []

        for c in carriers:
            prev_status = c.authority_status
            new_status = "unknown"
            if c.mc_number or c.dot_number:
                try:
                    rec = (
                        await self.fmcsa_client.fetch_by_mc(c.mc_number)
                        if c.mc_number
                        else await self.fmcsa_client.fetch_by_dot(c.dot_number or "")
                    )
                    if rec is not None:
                        new_status = rec.authority_status.lower()
                except FMCSAClientError:
                    new_status = "error"

            changed = prev_status is not None and prev_status.lower() != new_status
            alerted = False
            if new_status not in ("unknown", "error"):
                c.authority_status = new_status
            if changed:
                await notif_svc.emit_event(
                    event_type="broker_status_change",
                    organization_id=self.org_id,
                    title=f"Carrier authority status changed: {c.legal_name}",
                    body=f"MC {c.mc_number or 'N/A'} changed from '{prev_status}' to '{new_status}'.",
                    resource_id=str(c.id),
                    state=f"status_{new_status}",
                )
                alerted = True

            results.append(
                CarrierMonitorCheckResponse(
                    carrier_id=c.id,
                    mc_number=c.mc_number,
                    previous_status=prev_status,
                    new_status=new_status,
                    status_changed=changed,
                    alert_emitted=alerted,
                )
            )

        policy = await self.get_or_init_policy()
        policy.last_fmcsa_recheck_at = datetime.now(UTC)
        await self.db.flush()
        return results
