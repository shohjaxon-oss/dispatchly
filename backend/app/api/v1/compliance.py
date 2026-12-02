"""Compliance Vault & Expiry Monitoring API router (Step 08.4)."""

from __future__ import annotations

import mimetypes
import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session
from app.schemas.compliance import (
    CarrierMonitorCheckResponse,
    CarrierPacketRequest,
    CarrierPacketResponse,
    ComplianceDocConfirmRequest,
    ComplianceDocResponse,
    CompliancePolicyResponse,
    CompliancePolicyUpdate,
    ExpiringItemResponse,
)
from app.services.compliance.service import ComplianceVaultService

router = APIRouter(prefix="/compliance", tags=["compliance"])


def _comp_svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> ComplianceVaultService:
    return ComplianceVaultService(db=db, organization_id=user.org_id)


@router.get("/policy", response_model=CompliancePolicyResponse)
async def get_compliance_policy(
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
) -> CompliancePolicyResponse:
    """Get tenant compliance monitoring policy (alert offsets, retention, driver opt-in)."""
    policy = await svc.get_or_init_policy()
    return CompliancePolicyResponse.model_validate(policy)


@router.put("/policy", response_model=CompliancePolicyResponse)
async def update_compliance_policy(
    body: CompliancePolicyUpdate,
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> CompliancePolicyResponse:
    """Update tenant compliance policy settings."""
    policy = await svc.update_policy(body, actor_id=user.user_id, actor_email=user.email)
    return CompliancePolicyResponse.model_validate(policy)


@router.get("/documents", response_model=list[ComplianceDocResponse])
async def list_compliance_documents(
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
    carrier_id: uuid.UUID | None = None,
    include_historical: bool = False,
) -> list[ComplianceDocResponse]:
    """List compliance documents filtered by role and carrier."""
    docs = await svc.list_documents(
        carrier_id=carrier_id,
        user_role=user.role,
        include_historical=include_historical,
    )
    out: list[ComplianceDocResponse] = []
    for d in docs:
        resp = ComplianceDocResponse.model_validate(d)
        resp.download_url = svc.storage.generate_presigned_download_url(d.original_s3_key)
        out.append(resp)
    return out


@router.post("/documents", response_model=ComplianceDocResponse, status_code=201)
async def upload_compliance_document(
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
    carrier_id: uuid.UUID = Form(...),
    doc_category: str = Form(...),
    file: UploadFile = File(...),
    driver_id: uuid.UUID | None = Form(None),
    proposed_expiry_date: datetime | None = Form(None),
    proposed_policy_number: str | None = Form(None),
) -> ComplianceDocResponse:
    """Upload a versioned compliance document (OCR dates require human confirmation)."""
    content = await file.read()
    filename = file.filename or f"compliance_{uuid.uuid4().hex[:8]}.pdf"
    mime_type = (
        file.content_type
        or mimetypes.guess_type(filename)[0]
        or "application/octet-stream"
    )
    doc = await svc.upload_document(
        carrier_id=carrier_id,
        doc_category=doc_category,
        filename=filename,
        content=content,
        mime_type=mime_type,
        driver_id=driver_id,
        proposed_expiry_date=proposed_expiry_date,
        proposed_policy_number=proposed_policy_number,
        actor_id=user.user_id,
        actor_email=user.email,
    )
    resp = ComplianceDocResponse.model_validate(doc)
    resp.download_url = svc.storage.generate_presigned_download_url(doc.original_s3_key)
    return resp


@router.post("/documents/{document_id}/confirm", response_model=ComplianceDocResponse)
async def confirm_compliance_document(
    document_id: uuid.UUID,
    body: ComplianceDocConfirmRequest,
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> ComplianceDocResponse:
    """Confirm compliance document expiry dates and policy numbers as authoritative."""
    doc = await svc.confirm_document(
        document_id=document_id,
        payload=body,
        actor_id=user.user_id,
        actor_email=user.email,
    )
    return ComplianceDocResponse.model_validate(doc)


@router.get("/documents/{document_id}/download", response_model=ComplianceDocResponse)
async def download_compliance_document(
    document_id: uuid.UUID,
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> ComplianceDocResponse:
    """Audit download access and return a presigned URL."""
    doc = await svc.record_download_audit(
        document_id=document_id,
        user_role=user.role,
        actor_id=user.user_id,
        actor_email=user.email,
    )
    resp = ComplianceDocResponse.model_validate(doc)
    resp.download_url = svc.storage.generate_presigned_download_url(doc.original_s3_key)
    return resp


@router.get("/expiring", response_model=list[ExpiringItemResponse])
async def list_expiring_documents(
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
    emit_alerts: bool = False,
) -> list[ExpiringItemResponse]:
    """List confirmed compliance items matching configured expiry alert offsets."""
    return await svc.run_expiry_monitor(emit_notifications=emit_alerts)


@router.post("/carrier-packet", response_model=CarrierPacketResponse)
async def build_carrier_onboarding_packet(
    body: CarrierPacketRequest,
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> CarrierPacketResponse:
    """Assemble confirmed carrier compliance documents into a broker onboarding packet."""
    packet_bytes, sha256_hex, complete, missing, included, queued = (
        await svc.build_carrier_packet(
            req=body,
            actor_id=user.user_id,
            actor_email=user.email,
        )
    )
    return CarrierPacketResponse(
        complete=complete,
        missing_categories=missing,
        included_documents=included,
        sha256=sha256_hex,
        size_bytes=len(packet_bytes),
        queued_for_delivery=queued,
    )


@router.post("/fmcsa-recheck", response_model=list[CarrierMonitorCheckResponse])
async def recheck_carrier_fmcsa(
    svc: Annotated[ComplianceVaultService, Depends(_comp_svc)],
    _: Annotated[CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))],
) -> list[CarrierMonitorCheckResponse]:
    """Run periodic FMCSA status check across tenant carriers and emit alerts on changes."""
    return await svc.monitor_carriers_fmcsa()
