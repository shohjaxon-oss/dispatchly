"""Load Document Management & Quality Verification Service (Step 07).

Handles original document uploads (BOL, POD, Rate Con), quality guards,
hash-based deduplication, review lifecycle, and invoicing readiness checks.
"""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.domain import Load, LoadEvent
from app.schemas.errors import ConflictError, NotFoundError, ValidationError
from app.services.storage_service import StorageSecurityError, StorageService

MIN_DOCUMENT_SIZE_BYTES = 500


class DocumentService:
    """Manages load documents, quality checks, and invoicing compliance."""

    def __init__(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        storage: StorageService | None = None,
    ) -> None:
        self.db = db
        self.org_id = organization_id
        self.storage = storage or StorageService(org_id=organization_id)

    async def upload_document(
        self,
        load_id: uuid.UUID,
        document_type: str,
        filename: str,
        content: bytes,
        mime_type: str,
        driver_id: uuid.UUID | None = None,
        created_via: str = "dispatcher_upload",
        extracted_fields: dict[str, Any] | None = None,
    ) -> Document:
        # 1. Validate load belongs to tenant
        load = await self.db.get(Load, load_id)
        if not load or load.organization_id != self.org_id or load.deleted_at is not None:
            raise NotFoundError(f"Load {load_id} not found in this organization")

        # 2. Quality guard: minimum resolution / size check
        if len(content) < MIN_DOCUMENT_SIZE_BYTES:
            raise ValidationError(
                f"Document '{filename}' is too small or corrupt ({len(content)} bytes). "
                "Please upload a clear, legible photo or full document."
            )

        # 3. Upload to tenant-isolated storage with virus/polyglot defense
        try:
            storage_key, sha256_hash, size_bytes = self.storage.upload_bytes(
                folder="documents",
                filename=filename,
                data=content,
                content_type=mime_type,
            )
        except StorageSecurityError as err:
            raise ValidationError(str(err)) from err

        # 4. Deduplication: check if exact identical file exists for this load
        dup_stmt = select(Document).where(
            Document.load_id == load_id,
            Document.sha256_hash == sha256_hash,
            Document.deleted_at.is_(None),
        )
        dup_res = await self.db.execute(dup_stmt)
        if dup_res.scalar_one_or_none() is not None:
            raise ConflictError(f"Identical document '{filename}' has already been uploaded for this load")

        # 5. Persist document
        doc = Document(
            organization_id=self.org_id,
            load_id=load_id,
            driver_id=driver_id,
            document_type=document_type.lower(),
            original_s3_key=storage_key,
            original_filename=filename,
            mime_type=mime_type,
            file_size_bytes=size_bytes,
            sha256_hash=sha256_hash,
            status="pending_review",
            extracted_fields=extracted_fields or {},
            created_via=created_via,
        )
        self.db.add(doc)

        # 6. Record timeline event
        event = LoadEvent(
            organization_id=self.org_id,
            load_id=load_id,
            event_type="note",
            text=f"Document uploaded: {document_type.upper()} ({filename}) via {created_via}",
            payload={"document_id": str(doc.id), "document_type": document_type, "filename": filename},
            occurred_at=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(event)
        await self.db.commit()
        return doc

    async def list_documents_for_load(self, load_id: uuid.UUID) -> list[Document]:
        stmt = (
            select(Document)
            .where(
                Document.load_id == load_id,
                Document.organization_id == self.org_id,
                Document.deleted_at.is_(None),
            )
            .order_by(Document.created_at.desc())
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def confirm_document(
        self,
        document_id: uuid.UUID,
        reviewer_id: uuid.UUID,
        notes: str | None = None,
    ) -> Document:
        doc = await self.db.get(Document, document_id)
        if not doc or doc.organization_id != self.org_id or doc.deleted_at is not None:
            raise NotFoundError(f"Document {document_id} not found")

        doc.status = "confirmed"
        doc.reviewer_id = reviewer_id
        doc.reviewer_notes = notes

        event = LoadEvent(
            organization_id=self.org_id,
            load_id=doc.load_id,
            event_type="note",
            actor_id=reviewer_id,
            text=f"Document confirmed: {doc.document_type.upper()} ({doc.original_filename})"
            + (f" Notes: {notes}" if notes else ""),
            payload={"document_id": str(doc.id), "status": "confirmed"},
            occurred_at=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(event)
        await self.db.commit()
        return doc

    async def reject_document(
        self,
        document_id: uuid.UUID,
        reviewer_id: uuid.UUID,
        reason: str | None = None,
    ) -> Document:
        doc = await self.db.get(Document, document_id)
        if not doc or doc.organization_id != self.org_id or doc.deleted_at is not None:
            raise NotFoundError(f"Document {document_id} not found")

        doc.status = "rejected"
        doc.reviewer_id = reviewer_id
        doc.reviewer_notes = reason

        event = LoadEvent(
            organization_id=self.org_id,
            load_id=doc.load_id,
            event_type="note",
            actor_id=reviewer_id,
            text=f"Document rejected: {doc.document_type.upper()} ({doc.original_filename}). Reason: {reason or 'Unspecified'}",
            payload={"document_id": str(doc.id), "status": "rejected", "reason": reason},
            occurred_at=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(event)
        await self.db.commit()
        return doc

    async def verify_load_invoicing_eligibility(self, load_id: uuid.UUID) -> tuple[bool, str | None]:
        """Verifies load has all required confirmed documents (at least 1 BOL and 1 POD)."""
        stmt = select(Document).where(
            Document.load_id == load_id,
            Document.organization_id == self.org_id,
            Document.status == "confirmed",
            Document.deleted_at.is_(None),
        )
        res = await self.db.execute(stmt)
        docs = list(res.scalars().all())
        types = {d.document_type for d in docs}

        missing = []
        if "bol" not in types:
            missing.append("BOL (Bill of Lading)")
        if "pod" not in types:
            missing.append("POD (Proof of Delivery)")

        if missing:
            return (
                False,
                f"Cannot invoice load: Missing required confirmed documents: {', '.join(missing)}.",
            )
        return True, None
