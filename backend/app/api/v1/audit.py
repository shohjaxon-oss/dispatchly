"""Audit Log Query & Cryptographic Chain Verification API (Z1)."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_role
from app.db.session import get_session
from app.models.audit import AuditLog
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("")
async def list_audit_logs(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[dict[str, Any]]:
    """List tenant-scoped tamper-evident audit log entries."""
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == user.org_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = list((await db.scalars(stmt)).all())
    return [
        {
            "id": str(r.id),
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "actor_email": r.actor_email,
            "payload": r.payload,
            "previous_hash": r.previous_hash,
            "entry_hash": r.entry_hash,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/verify")
async def verify_audit_chain(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> dict[str, Any]:
    """Verify HMAC-SHA256 hash chain integrity for the current tenant."""
    valid, broken_id = await AuditService(db).verify_chain(user.org_id)
    return {
        "valid": valid,
        "broken_entry_id": str(broken_id) if broken_id else None,
    }
