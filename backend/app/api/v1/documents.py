"""Load Documents API router (Step 07)."""

from __future__ import annotations

import mimetypes
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_session
from app.schemas.document import DocumentResponse, DocumentReviewRequest
from app.services.document_service import DocumentService

router = APIRouter(tags=["documents"])


def _doc_svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> DocumentService:
    return DocumentService(db=db, organization_id=user.org_id)


@router.get("/loads/{load_id}/documents", response_model=list[DocumentResponse])
async def list_documents(
    load_id: uuid.UUID,
    svc: Annotated[DocumentService, Depends(_doc_svc)],
) -> list[DocumentResponse]:
    """Retrieves all documents associated with a specific load."""
    docs = await svc.list_documents_for_load(load_id)
    responses = []
    for d in docs:
        download_url = svc.storage.generate_presigned_download_url(d.original_s3_key)
        resp = DocumentResponse.model_validate(d)
        resp.download_url = download_url
        responses.append(resp)
    return responses


@router.post("/loads/{load_id}/documents", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    load_id: uuid.UUID,
    svc: Annotated[DocumentService, Depends(_doc_svc)],
    file: UploadFile = File(...),
    document_type: str = Form(...),
) -> DocumentResponse:
    """Uploads a freight document (BOL, POD, Rate Con) with quality check and deduplication."""
    content = await file.read()
    filename = file.filename or f"doc_{uuid.uuid4().hex[:8]}.pdf"
    mime_type = file.content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"

    doc = await svc.upload_document(
        load_id=load_id,
        document_type=document_type,
        filename=filename,
        content=content,
        mime_type=mime_type,
        created_via="dispatcher_upload",
    )
    download_url = svc.storage.generate_presigned_download_url(doc.original_s3_key)
    resp = DocumentResponse.model_validate(doc)
    resp.download_url = download_url
    return resp


@router.post("/documents/{document_id}/confirm", response_model=DocumentResponse)
async def confirm_document(
    document_id: uuid.UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[DocumentService, Depends(_doc_svc)],
    body: DocumentReviewRequest | None = None,
) -> DocumentResponse:
    """Confirms a reviewed document for load invoicing eligibility."""
    doc = await svc.confirm_document(
        document_id=document_id,
        reviewer_id=user.user_id,
        notes=body.notes if body else None,
    )
    download_url = svc.storage.generate_presigned_download_url(doc.original_s3_key)
    resp = DocumentResponse.model_validate(doc)
    resp.download_url = download_url
    return resp


@router.post("/documents/{document_id}/reject", response_model=DocumentResponse)
async def reject_document(
    document_id: uuid.UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    svc: Annotated[DocumentService, Depends(_doc_svc)],
    body: DocumentReviewRequest | None = None,
) -> DocumentResponse:
    """Rejects a blurry, invalid, or mismatched document."""
    doc = await svc.reject_document(
        document_id=document_id,
        reviewer_id=user.user_id,
        reason=body.notes if body else None,
    )
    download_url = svc.storage.generate_presigned_download_url(doc.original_s3_key)
    resp = DocumentResponse.model_validate(doc)
    resp.download_url = download_url
    return resp
