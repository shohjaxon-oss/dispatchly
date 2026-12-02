"""Invoicing & Factoring Packet API router (Step 08.3)."""

from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.invoicing import (
    AccessorialClaimCalcRequest,
    AccessorialClaimCalcResponse,
    AgingReportResponse,
    InvoiceCreateRequest,
    InvoicePaymentCreate,
    InvoiceResponse,
    InvoiceSendRequest,
    InvoiceVoidRequest,
    PacketCompletenessResponse,
)
from app.services.invoicing.service import InvoicingService

router = APIRouter(tags=["invoicing"])


def _inv_svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> InvoicingService:
    return InvoicingService(db=db, organization_id=user.org_id)


@router.get("/invoices", response_model=list[InvoiceResponse])
async def list_invoices(
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
    status: str | None = None,
    broker_id: uuid.UUID | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[InvoiceResponse]:
    """List tenant invoices filtered by status or broker."""
    items = await svc.list_invoices(
        status=status, broker_id=broker_id, limit=limit, offset=offset
    )
    return [InvoiceResponse.model_validate(i) for i in items]


@router.get("/invoices/reports/aging", response_model=AgingReportResponse)
async def get_aging_report(
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
) -> AgingReportResponse:
    """Return accounts-receivable aging buckets for the current tenant."""
    return await svc.get_aging_report()


@router.post("/loads/{load_id}/invoices", response_model=InvoiceResponse, status_code=201)
async def create_load_invoice(
    load_id: uuid.UUID,
    body: InvoiceCreateRequest,
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> InvoiceResponse:
    """Create a draft invoice for a load using gap-free carrier numbering."""
    inv = await svc.create_invoice(
        load_id=load_id,
        payload=body,
        actor_id=user.user_id,
        actor_email=user.email,
    )
    return InvoiceResponse.model_validate(inv)


@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: uuid.UUID,
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
) -> InvoiceResponse:
    """Get invoice details including line items and recorded payments."""
    inv = await svc.get_invoice(invoice_id)
    return InvoiceResponse.model_validate(inv)


@router.get("/invoices/{invoice_id}/pdf")
async def download_invoice_pdf(
    invoice_id: uuid.UUID,
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
    locale: Literal["en", "uz", "ru"] = "en",
) -> Response:
    """Render and return the deterministic PDF for an invoice."""
    inv = await svc.get_invoice(invoice_id)
    pdf_bytes = await svc.render_invoice_pdf_bytes(inv.id, locale=locale)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{inv.invoice_number}.pdf"'
        },
    )


@router.post("/invoices/{invoice_id}/packet", response_model=PacketCompletenessResponse)
async def check_and_build_packet(
    invoice_id: uuid.UUID,
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
    packet_format: Literal["pdf", "zip"] = "pdf",
    locale: Literal["en", "uz", "ru"] = "en",
    require_complete: bool = False,
) -> PacketCompletenessResponse:
    """Validate packet completeness and assemble factoring PDF/ZIP packet."""
    inv = await svc.get_invoice(invoice_id)
    complete, missing, confirmed, _ = await svc.check_packet_completeness(inv.load_id)
    if require_complete and not complete:
        return PacketCompletenessResponse(
            complete=False,
            missing_documents=missing,
            confirmed_documents=confirmed,
            packet_format=packet_format,
        )
    packet_bytes, sha256_hex, _, _, _ = await svc.build_packet(
        invoice_id=inv.id,
        packet_format=packet_format,
        locale=locale,
        require_complete=False,
        actor_id=user.user_id,
        actor_email=user.email,
    )
    return PacketCompletenessResponse(
        complete=complete,
        missing_documents=missing,
        confirmed_documents=confirmed,
        packet_format=packet_format,
        sha256=sha256_hex,
        size_bytes=len(packet_bytes),
    )


@router.post("/invoices/{invoice_id}/send", response_model=InvoiceResponse)
async def send_invoice(
    invoice_id: uuid.UUID,
    body: InvoiceSendRequest,
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> InvoiceResponse:
    """Approve and queue invoice/factoring packet submission via outbox."""
    inv = await svc.send_invoice(
        invoice_id=invoice_id,
        payload=body,
        actor_id=user.user_id,
        actor_email=user.email,
    )
    return InvoiceResponse.model_validate(inv)


@router.post("/invoices/{invoice_id}/void", response_model=InvoiceResponse)
async def void_invoice(
    invoice_id: uuid.UUID,
    body: InvoiceVoidRequest,
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("admin", "owner", "superuser"))
    ],
) -> InvoiceResponse:
    """Void a draft/sent invoice with audit reason."""
    inv = await svc.void_invoice(
        invoice_id=invoice_id,
        reason=body.reason,
        actor_id=user.user_id,
        actor_email=user.email,
    )
    return InvoiceResponse.model_validate(inv)


@router.post("/invoices/{invoice_id}/payments", response_model=InvoiceResponse)
async def record_invoice_payment(
    invoice_id: uuid.UUID,
    body: InvoicePaymentCreate,
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> InvoiceResponse:
    """Record a manual payment against an invoice (no automatic money movement)."""
    inv = await svc.record_payment(
        invoice_id=invoice_id,
        payload=body,
        actor_id=user.user_id,
        actor_email=user.email,
    )
    return InvoiceResponse.model_validate(inv)


@router.post(
    "/loads/{load_id}/accessorial-claims/calculate",
    response_model=AccessorialClaimCalcResponse,
)
async def calculate_accessorial_claim(
    load_id: uuid.UUID,
    body: AccessorialClaimCalcRequest,
    svc: Annotated[InvoicingService, Depends(_inv_svc)],
) -> AccessorialClaimCalcResponse:
    """Compute detention or layover claim from real arrival/departure events."""
    return await svc.calculate_accessorial_claim(load_id=load_id, req=body)
