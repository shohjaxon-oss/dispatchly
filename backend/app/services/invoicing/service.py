"""Invoicing, Factoring Packet, Accessorial Claims, and Payment Tracking Service (Step 08.3)."""

from __future__ import annotations

import asyncio
import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import Organization
from app.models.document import Document
from app.models.domain import Broker, CarrierClient, Load, LoadEvent, LoadRateItem
from app.models.extraction import ExtractionRecord
from app.models.invoicing import (
    Invoice,
    InvoiceLineItem,
    InvoicePayment,
    InvoiceSequence,
)
from app.schemas.errors import ConflictError, NotFoundError, ValidationError
from app.schemas.invoicing import (
    AccessorialClaimCalcRequest,
    AccessorialClaimCalcResponse,
    AgingBucket,
    AgingReportResponse,
    InvoiceCreateRequest,
    InvoiceLineCreate,
    InvoicePaymentCreate,
    InvoiceSendRequest,
)
from app.services.audit_service import AuditService
from app.services.invoicing.pdf_builder import (
    InvoicePdfInput,
    build_factoring_packet,
    render_invoice_pdf,
)
from app.services.outbox_service import OutboxService
from app.services.storage_service import StorageService

TWO_PLACES = Decimal("0.01")

# Per-(org_id, carrier_id) lock guarantees zero race gaps even in unit/SQLite environments
_SEQ_LOCKS: dict[tuple[uuid.UUID, uuid.UUID], asyncio.Lock] = {}


def _get_seq_lock(org_id: uuid.UUID, carrier_id: uuid.UUID) -> asyncio.Lock:
    key = (org_id, carrier_id)
    if key not in _SEQ_LOCKS:
        _SEQ_LOCKS[key] = asyncio.Lock()
    return _SEQ_LOCKS[key]


def _money(val: Decimal | float | int | str) -> Decimal:
    return Decimal(str(val)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


class InvoicingService:
    """Manages invoices, PDFs, factoring packets, detention claims, and payment aging."""

    def __init__(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        storage: StorageService | None = None,
    ) -> None:
        self.db = db
        self.org_id = organization_id
        self.storage = storage or StorageService(org_id=organization_id)
        self.audit = AuditService(db)

    async def allocate_invoice_number(
        self,
        carrier_id: uuid.UUID,
        issued_at: datetime | None = None,
    ) -> str:
        """Allocate a gap-free, race-safe invoice number per (organization_id, carrier_id)."""
        year = (issued_at or datetime.now(UTC)).year
        lock = _get_seq_lock(self.org_id, carrier_id)
        async with lock:
            stmt = (
                select(InvoiceSequence)
                .where(
                    InvoiceSequence.organization_id == self.org_id,
                    InvoiceSequence.carrier_id == carrier_id,
                )
                .with_for_update()
            )
            seq = await self.db.scalar(stmt)
            if seq is None:
                seq = InvoiceSequence(
                    organization_id=self.org_id,
                    carrier_id=carrier_id,
                    prefix="INV",
                    last_number=0,
                )
                self.db.add(seq)
                await self.db.flush()

            seq.last_number += 1
            next_num = seq.last_number
            prefix = seq.prefix or "INV"
            await self.db.flush()
            return f"{prefix}-{year}-{next_num:05d}"

    async def _get_load_or_404(self, load_id: uuid.UUID) -> Load:
        load = await self.db.get(Load, load_id)
        if not load or load.organization_id != self.org_id or load.deleted_at is not None:
            raise NotFoundError(f"Load {load_id} not found")
        return load

    async def get_invoice(self, invoice_id: uuid.UUID) -> Invoice:
        inv = await self.db.get(Invoice, invoice_id)
        if not inv or inv.organization_id != self.org_id or inv.deleted_at is not None:
            raise NotFoundError(f"Invoice {invoice_id} not found")
        return inv

    async def list_invoices(
        self,
        *,
        status: str | None = None,
        broker_id: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Invoice]:
        stmt = (
            select(Invoice)
            .where(Invoice.organization_id == self.org_id, Invoice.deleted_at.is_(None))
            .order_by(Invoice.issued_at.desc())
            .limit(limit)
            .offset(offset)
        )
        if status:
            stmt = stmt.where(Invoice.status == status)
        if broker_id:
            stmt = stmt.where(Invoice.broker_id == broker_id)
        res = await self.db.scalars(stmt)
        return list(res.all())

    async def create_invoice(
        self,
        *,
        load_id: uuid.UUID,
        payload: InvoiceCreateRequest,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> Invoice:
        """Create a draft invoice from load rate items and optional accessorial lines."""
        load = await self._get_load_or_404(load_id)
        if not load.carrier_id:
            raise ValidationError("Load must be assigned to a carrier before invoicing.")

        issued_at = datetime.now(UTC)
        due_date = issued_at + timedelta(days=payload.due_days)
        invoice_number = await self.allocate_invoice_number(load.carrier_id, issued_at)

        inv = Invoice(
            organization_id=self.org_id,
            load_id=load.id,
            carrier_id=load.carrier_id,
            broker_id=load.broker_id,
            invoice_number=invoice_number,
            status="draft",
            currency=load.currency or "USD",
            payment_terms=payload.payment_terms,
            due_date=due_date,
            issued_at=issued_at,
            subtotal_usd=Decimal("0.00"),
            total_usd=Decimal("0.00"),
            amount_paid_usd=Decimal("0.00"),
            notes=payload.notes,
            created_by=actor_id,
        )
        self.db.add(inv)
        await self.db.flush()

        line_models: list[InvoiceLineItem] = []
        subtotal = Decimal("0.00")

        if payload.include_load_rate_items:
            rate_stmt = select(LoadRateItem).where(
                LoadRateItem.organization_id == self.org_id,
                LoadRateItem.load_id == load.id,
            )
            rate_items = list((await self.db.scalars(rate_stmt)).all())
            for ri in rate_items:
                amt = _money(ri.amount)
                subtotal += amt
                line = InvoiceLineItem(
                    organization_id=self.org_id,
                    invoice_id=inv.id,
                    rate_item_id=ri.id,
                    item_type=ri.item_type,
                    description=ri.notes or f"{ri.item_type.replace('_', ' ').title()} charge",
                    quantity=Decimal("1.00"),
                    unit_rate_usd=amt,
                    amount_usd=amt,
                )
                line_models.append(line)
                self.db.add(line)

        for extra in payload.extra_lines:
            qty = _money(extra.quantity)
            rate = _money(extra.unit_rate_usd)
            amt = _money(qty * rate)
            subtotal += amt
            line = InvoiceLineItem(
                organization_id=self.org_id,
                invoice_id=inv.id,
                rate_item_id=extra.rate_item_id,
                evidence_document_id=extra.evidence_document_id,
                item_type=extra.item_type,
                description=extra.description,
                quantity=qty,
                unit_rate_usd=rate,
                amount_usd=amt,
            )
            line_models.append(line)
            self.db.add(line)

        if not line_models and load.target_rate is not None:
            amt = _money(load.target_rate)
            subtotal += amt
            line = InvoiceLineItem(
                organization_id=self.org_id,
                invoice_id=inv.id,
                item_type="linehaul",
                description="Linehaul freight charge",
                quantity=Decimal("1.00"),
                unit_rate_usd=amt,
                amount_usd=amt,
            )
            line_models.append(line)
            self.db.add(line)

        inv.subtotal_usd = _money(subtotal)
        inv.total_usd = _money(subtotal)
        inv.lines = line_models
        await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action="invoice.created_draft",
            resource_type="invoice",
            resource_id=str(inv.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "invoice_number": inv.invoice_number,
                "load_id": str(load.id),
                "total_usd": str(inv.total_usd),
            },
        )
        return inv

    async def check_packet_completeness(
        self,
        load_id: uuid.UUID,
        *,
        require_ratecon: bool = False,
    ) -> tuple[bool, list[str], list[str], list[Document]]:
        """Verify Step 07 confirmed BOL + POD (and optional rate confirmation)."""
        stmt = select(Document).where(
            Document.organization_id == self.org_id,
            Document.load_id == load_id,
            Document.deleted_at.is_(None),
        )
        docs = list((await self.db.scalars(stmt)).all())
        confirmed = [d for d in docs if d.status == "confirmed"]
        confirmed_types = {d.document_type for d in confirmed}

        missing: list[str] = []
        if "bol" not in confirmed_types:
            missing.append("bol")
        if "pod" not in confirmed_types:
            missing.append("pod")
        if require_ratecon and "ratecon" not in confirmed_types:
            missing.append("ratecon")

        confirmed_names = [f"{d.document_type}:{d.original_filename}" for d in confirmed]
        return len(missing) == 0, missing, confirmed_names, confirmed

    async def render_invoice_pdf_bytes(
        self,
        invoice_id: uuid.UUID,
        locale: Literal["en", "uz", "ru"] = "en",
    ) -> bytes:
        inv = await self.get_invoice(invoice_id)
        org = await self.db.get(Organization, self.org_id)
        carrier = await self.db.get(CarrierClient, inv.carrier_id)
        broker = await self.db.get(Broker, inv.broker_id) if inv.broker_id else None
        load = await self.db.get(Load, inv.load_id)

        line_stmt = select(InvoiceLineItem).where(
            InvoiceLineItem.organization_id == self.org_id,
            InvoiceLineItem.invoice_id == inv.id,
        )
        lines_orm = inv.lines or list((await self.db.scalars(line_stmt)).all())

        ref_num = (
            load.reference_numbers[0]
            if load and load.reference_numbers
            else str(inv.load_id)[:8]
        )

        pdf_input = InvoicePdfInput(
            tenant_name=org.name if org else "Dispatchly Carrier",
            carrier_name=carrier.legal_name if carrier else "Carrier",
            carrier_mc=carrier.mc_number if carrier else None,
            broker_name=broker.name if broker else "Broker",
            broker_mc=broker.mc_number if broker else None,
            invoice_number=inv.invoice_number,
            issued_at=inv.issued_at,
            due_date=inv.due_date,
            payment_terms=inv.payment_terms,
            currency=inv.currency,
            load_reference=ref_num,
            lines=[
                (
                    li.description,
                    _money(li.quantity),
                    _money(li.unit_rate_usd),
                    _money(li.amount_usd),
                )
                for li in lines_orm
            ],
            subtotal_usd=_money(inv.subtotal_usd),
            total_usd=_money(inv.total_usd),
            amount_paid_usd=_money(inv.amount_paid_usd),
            notes=inv.notes,
            locale=locale,
        )
        return render_invoice_pdf(pdf_input)

    async def build_packet(
        self,
        *,
        invoice_id: uuid.UUID,
        packet_format: Literal["pdf", "zip"] = "pdf",
        locale: Literal["en", "uz", "ru"] = "en",
        require_complete: bool = True,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> tuple[bytes, str, bool, list[str], list[str]]:
        """Assemble factoring packet (invoice PDF + confirmed load documents)."""
        inv = await self.get_invoice(invoice_id)
        complete, missing, confirmed_names, confirmed_docs = (
            await self.check_packet_completeness(inv.load_id)
        )
        if require_complete and not complete:
            raise ValidationError(
                f"Cannot build complete factoring packet; missing confirmed document(s): {', '.join(missing)}"
            )

        inv_pdf = await self.render_invoice_pdf_bytes(inv.id, locale=locale)
        attachments: list[tuple[str, str, bytes]] = []
        for doc in confirmed_docs:
            raw = self.storage.download_bytes(doc.original_s3_key)
            if raw is None:
                raw = f"Document reference: {doc.original_filename} ({doc.sha256_hash})".encode()
            attachments.append((doc.document_type, doc.original_filename, raw))

        packet_bytes, sha256_hex = build_factoring_packet(
            invoice_pdf=inv_pdf,
            invoice_number=inv.invoice_number,
            attachments=attachments,
            packet_format=packet_format,
        )

        await self.audit.log_action(
            organization_id=self.org_id,
            action="invoice.packet_built",
            resource_type="invoice",
            resource_id=str(inv.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "invoice_number": inv.invoice_number,
                "packet_format": packet_format,
                "sha256": sha256_hex,
                "complete": complete,
                "missing": missing,
            },
        )
        return packet_bytes, sha256_hex, complete, missing, confirmed_names

    async def send_invoice(
        self,
        *,
        invoice_id: uuid.UUID,
        payload: InvoiceSendRequest,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> Invoice:
        """Send invoice/factoring packet via approved-draft outbox flow and freeze PDF snapshot."""
        if not payload.approved_by_dispatcher:
            raise ValidationError(
                "External invoice submission requires explicit human approval (approved_by_dispatcher=true)."
            )

        inv = await self.get_invoice(invoice_id)
        if inv.status == "void":
            raise ConflictError("Cannot send a voided invoice.")
        if inv.status != "draft":
            raise ConflictError(
                f"Invoice {inv.invoice_number} is already in status '{inv.status}' and immutable."
            )

        complete, missing, _, _ = await self.check_packet_completeness(inv.load_id)
        if payload.include_packet and not complete:
            raise ValidationError(
                f"Packet completeness check failed; missing confirmed document(s): {', '.join(missing)}"
            )

        # Render & store immutable PDF snapshot
        pdf_bytes = await self.render_invoice_pdf_bytes(inv.id, locale=payload.locale)
        storage_key, sha256_hex, _ = self.storage.upload_bytes(
            folder="invoices",
            filename=f"{inv.invoice_number}.pdf",
            data=pdf_bytes,
            content_type="application/pdf",
        )

        now = datetime.now(UTC)
        inv.status = "sent"
        inv.sent_at = now
        inv.immutable_pdf_s3_key = storage_key
        inv.immutable_pdf_sha256 = sha256_hex
        inv.recipient_email = payload.recipient_email
        inv.submission_channel = payload.submission_channel
        inv.version = (inv.version or 1) + 1

        if payload.submission_channel in ("broker_email", "factor_email"):
            await OutboxService(self.db).record_event(
                organization_id=self.org_id,
                event_type="invoice.submission_requested",
                aggregate_type="invoice",
                aggregate_id=str(inv.id),
                payload={
                    "idempotency_key": f"inv-send:{inv.id}:{sha256_hex[:16]}",
                    "invoice_id": str(inv.id),
                    "invoice_number": inv.invoice_number,
                    "recipient_email": payload.recipient_email,
                    "channel": payload.submission_channel,
                    "include_packet": payload.include_packet,
                    "packet_format": payload.packet_format,
                    "immutable_pdf_s3_key": storage_key,
                    "immutable_pdf_sha256": sha256_hex,
                },
            )

        await self.db.flush()
        await self.audit.log_action(
            organization_id=self.org_id,
            action="invoice.status_sent",
            resource_type="invoice",
            resource_id=str(inv.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "invoice_number": inv.invoice_number,
                "recipient_email": payload.recipient_email,
                "channel": payload.submission_channel,
                "immutable_pdf_sha256": sha256_hex,
            },
        )
        return inv

    async def void_invoice(
        self,
        *,
        invoice_id: uuid.UUID,
        reason: str,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> Invoice:
        inv = await self.get_invoice(invoice_id)
        if inv.status == "paid":
            raise ConflictError("Cannot void a fully paid invoice.")
        if inv.status == "void":
            return inv

        prev_status = inv.status
        inv.status = "void"
        inv.notes = f"{inv.notes or ''}\n[VOID]: {reason}".strip()
        inv.version = (inv.version or 1) + 1
        await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action="invoice.status_void",
            resource_type="invoice",
            resource_id=str(inv.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={"from_status": prev_status, "reason": reason},
        )
        return inv

    async def record_payment(
        self,
        *,
        invoice_id: uuid.UUID,
        payload: InvoicePaymentCreate,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> Invoice:
        """Manually record payment received (NO automated money movement)."""
        inv = await self.get_invoice(invoice_id)
        if inv.status in ("draft", "void"):
            raise ConflictError(
                f"Cannot record payment on invoice in status '{inv.status}'."
            )

        amt = _money(payload.amount_usd)
        paid_at = payload.paid_at or datetime.now(UTC)

        pmt = InvoicePayment(
            organization_id=self.org_id,
            invoice_id=inv.id,
            amount_usd=amt,
            paid_at=paid_at,
            payment_method=payload.payment_method,
            reference=payload.reference,
            notes=payload.notes,
            recorded_by=actor_id,
        )
        self.db.add(pmt)

        new_paid = _money(Decimal(str(inv.amount_paid_usd)) + amt)
        total = _money(inv.total_usd)
        inv.amount_paid_usd = new_paid

        prev_status = inv.status
        if new_paid >= total:
            inv.status = "paid"
            inv.paid_at = paid_at
        else:
            inv.status = "partially_paid"
        inv.version = (inv.version or 1) + 1

        if inv.payments is not None:
            inv.payments.append(pmt)
        await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action=f"invoice.payment_recorded_{inv.status}",
            resource_type="invoice",
            resource_id=str(inv.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "from_status": prev_status,
                "to_status": inv.status,
                "payment_usd": str(amt),
                "total_paid_usd": str(new_paid),
                "reference": payload.reference,
            },
        )
        return inv

    async def calculate_accessorial_claim(
        self,
        *,
        load_id: uuid.UUID,
        req: AccessorialClaimCalcRequest,
    ) -> AccessorialClaimCalcResponse:
        """Compute detention or layover from real stop arrival/departure LoadEvents.

        Missing timestamps or missing broker rate terms yield computable=False and amount_usd=None.
        """
        await self._get_load_or_404(load_id)

        ev_stmt = (
            select(LoadEvent)
            .where(
                LoadEvent.organization_id == self.org_id,
                LoadEvent.load_id == load_id,
            )
            .order_by(LoadEvent.occurred_at.asc())
        )
        events = list((await self.db.scalars(ev_stmt)).all())

        arrival_at: datetime | None = None
        departure_at: datetime | None = None

        for ev in events:
            tag = str((ev.payload or {}).get("stop_event", "")).lower()
            seq = (ev.payload or {}).get("stop_sequence")
            if req.stop_sequence is not None and seq is not None and int(seq) != req.stop_sequence:
                continue
            txt = (ev.text or "").lower()
            if tag == "arrived" or "arrived at" in txt:
                if arrival_at is None:
                    arrival_at = ev.occurred_at
            elif tag == "departed" or "departed" in txt or "loaded" in txt or "unloaded" in txt:
                departure_at = ev.occurred_at

        if arrival_at is None or departure_at is None:
            return AccessorialClaimCalcResponse(
                computable=False,
                claim_type=req.claim_type,
                amount_usd=None,
                billable_hours=None,
                total_dwell_hours=None,
                free_time_hours=req.free_time_hours,
                hourly_rate_usd=req.hourly_rate_usd,
                arrival_at=arrival_at,
                departure_at=departure_at,
                reason="Missing real arrival and/or departure stop timestamps.",
            )

        if departure_at <= arrival_at:
            return AccessorialClaimCalcResponse(
                computable=False,
                claim_type=req.claim_type,
                amount_usd=None,
                billable_hours=None,
                total_dwell_hours=None,
                free_time_hours=req.free_time_hours,
                hourly_rate_usd=req.hourly_rate_usd,
                arrival_at=arrival_at,
                departure_at=departure_at,
                reason="Departure timestamp is not after arrival timestamp.",
            )

        # Look up extracted rate-con detention/layover terms if caller left them unspecified
        free_hours = req.free_time_hours
        hourly_rate = req.hourly_rate_usd
        layover_flat = req.layover_flat_rate_usd

        if free_hours is None or hourly_rate is None or layover_flat is None:
            ext_stmt = (
                select(ExtractionRecord)
                .where(
                    ExtractionRecord.organization_id == self.org_id,
                    ExtractionRecord.load_id == load_id,
                )
                .order_by(ExtractionRecord.created_at.desc())
                .limit(1)
            )
            ext = await self.db.scalar(ext_stmt)
            if ext and isinstance(ext.extracted_data, dict):
                terms = ext.extracted_data.get("accessorial_terms") or {}
                if free_hours is None and terms.get("free_time_hours") is not None:
                    free_hours = Decimal(str(terms["free_time_hours"]))
                if hourly_rate is None and terms.get("detention_hourly_rate_usd") is not None:
                    hourly_rate = Decimal(str(terms["detention_hourly_rate_usd"]))
                if layover_flat is None and terms.get("layover_flat_rate_usd") is not None:
                    layover_flat = Decimal(str(terms["layover_flat_rate_usd"]))

        dwell_seconds = Decimal(str((departure_at - arrival_at).total_seconds()))
        dwell_hours = (dwell_seconds / Decimal("3600")).quantize(
            TWO_PLACES, rounding=ROUND_HALF_UP
        )

        if req.claim_type == "layover":
            if layover_flat is None:
                return AccessorialClaimCalcResponse(
                    computable=False,
                    claim_type="layover",
                    amount_usd=None,
                    billable_hours=None,
                    total_dwell_hours=dwell_hours,
                    free_time_hours=free_hours,
                    hourly_rate_usd=None,
                    arrival_at=arrival_at,
                    departure_at=departure_at,
                    reason="Missing broker layover flat rate terms from rate confirmation.",
                )
            amt = _money(layover_flat)
            summary = (
                f"Layover claim: dwell {dwell_hours}h "
                f"({arrival_at.isoformat()} -> {departure_at.isoformat()}) @ ${amt} flat"
            )
            return AccessorialClaimCalcResponse(
                computable=True,
                claim_type="layover",
                amount_usd=amt,
                billable_hours=dwell_hours,
                total_dwell_hours=dwell_hours,
                free_time_hours=free_hours,
                hourly_rate_usd=None,
                arrival_at=arrival_at,
                departure_at=departure_at,
                evidence_summary=summary,
                draft_line=InvoiceLineCreate(
                    item_type="layover",
                    description=summary[:255],
                    quantity=Decimal("1.00"),
                    unit_rate_usd=amt,
                ),
            )

        if free_hours is None or hourly_rate is None:
            return AccessorialClaimCalcResponse(
                computable=False,
                claim_type="detention",
                amount_usd=None,
                billable_hours=None,
                total_dwell_hours=dwell_hours,
                free_time_hours=free_hours,
                hourly_rate_usd=hourly_rate,
                arrival_at=arrival_at,
                departure_at=departure_at,
                reason="Missing detention free-time or hourly rate terms from rate confirmation.",
            )

        billable = max(Decimal("0.00"), (dwell_hours - free_hours)).quantize(
            TWO_PLACES, rounding=ROUND_HALF_UP
        )
        amt = _money(billable * hourly_rate)
        summary = (
            f"Detention claim: dwell {dwell_hours}h - free {free_hours}h = {billable}h "
            f"@ ${hourly_rate}/hr ({arrival_at.isoformat()} -> {departure_at.isoformat()})"
        )
        return AccessorialClaimCalcResponse(
            computable=True,
            claim_type="detention",
            amount_usd=amt,
            billable_hours=billable,
            total_dwell_hours=dwell_hours,
            free_time_hours=free_hours,
            hourly_rate_usd=_money(hourly_rate),
            arrival_at=arrival_at,
            departure_at=departure_at,
            evidence_summary=summary,
            draft_line=InvoiceLineCreate(
                item_type="detention",
                description=summary[:255],
                quantity=billable if billable > Decimal("0.00") else Decimal("1.00"),
                unit_rate_usd=_money(hourly_rate) if billable > Decimal("0.00") else Decimal("0.00"),
            ),
        )

    async def get_aging_report(self, as_of: datetime | None = None) -> AgingReportResponse:
        """Compute tenant AR aging buckets across sent / partially_paid / paid invoices."""
        now = as_of or datetime.now(UTC)
        stmt = select(Invoice).where(
            Invoice.organization_id == self.org_id,
            Invoice.deleted_at.is_(None),
            Invoice.status != "void",
        )
        invoices = list((await self.db.scalars(stmt)).all())

        buckets: dict[str, tuple[int, Decimal]] = {
            "current_0_30": (0, Decimal("0.00")),
            "days_31_60": (0, Decimal("0.00")),
            "days_61_90": (0, Decimal("0.00")),
            "over_90": (0, Decimal("0.00")),
        }
        total_outstanding = Decimal("0.00")
        total_paid = Decimal("0.00")

        for inv in invoices:
            paid = _money(inv.amount_paid_usd)
            total = _money(inv.total_usd)
            total_paid += paid

            if inv.status in ("sent", "partially_paid"):
                outstanding = max(Decimal("0.00"), total - paid)
                if outstanding <= Decimal("0.00"):
                    continue
                total_outstanding += outstanding
                ref_dt = inv.due_date or inv.issued_at
                if ref_dt.tzinfo is None:
                    ref_dt = ref_dt.replace(tzinfo=UTC)
                days_past = max(0, (now - ref_dt).days)
                if days_past <= 30:
                    key = "current_0_30"
                elif days_past <= 60:
                    key = "days_31_60"
                elif days_past <= 90:
                    key = "days_61_90"
                else:
                    key = "over_90"
                cnt, amt = buckets[key]
                buckets[key] = (cnt + 1, _money(amt + outstanding))

        return AgingReportResponse(
            total_outstanding_usd=_money(total_outstanding),
            total_paid_usd=_money(total_paid),
            buckets=[
                AgingBucket(
                    bucket=k,  # type: ignore[arg-type]
                    invoice_count=v[0],
                    outstanding_usd=v[1],
                )
                for k, v in buckets.items()
            ],
            generated_at=now,
        )
