"""Tamper-evident Audit Log service with HMAC-SHA256 hash chaining."""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import compute_audit_hash
from app.models.audit import AuditLog


def _serialize_audit_data(
    action: str,
    resource_type: str,
    resource_id: str | None,
    payload: dict[str, Any] | None,
) -> bytes:
    """Deterministic JSON serialization for hashing."""
    data = {
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "payload": payload or {},
    }
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


class AuditService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def log_action(
        self,
        *,
        organization_id: uuid.UUID,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
        payload: dict[str, Any] | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuditLog:
        """Create a new tamper-evident audit log entry in the tenant hash chain."""
        # Get the latest entry for this organization
        stmt = (
            select(AuditLog)
            .where(AuditLog.organization_id == organization_id)
            .order_by(AuditLog.created_at.desc())
            .limit(1)
        )
        latest = await self.db.scalar(stmt)
        previous_hash = latest.entry_hash if latest else None

        serialized = _serialize_audit_data(action, resource_type, resource_id, payload)
        entry_hash = compute_audit_hash(previous_hash, serialized)

        entry = AuditLog(
            organization_id=organization_id,
            actor_id=actor_id,
            actor_email=actor_email,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            payload=payload,
            ip_address=ip_address,
            user_agent=user_agent,
            previous_hash=previous_hash,
            entry_hash=entry_hash,
        )
        self.db.add(entry)
        await self.db.flush()
        return entry

    async def verify_chain(
        self,
        organization_id: uuid.UUID,
    ) -> tuple[bool, uuid.UUID | None]:
        """Verify the cryptographic integrity of the entire audit trail for a tenant.

        Returns:
            (True, None) if the chain is intact.
            (False, broken_id) if tampering is detected at a specific entry.

        """
        stmt = (
            select(AuditLog)
            .where(AuditLog.organization_id == organization_id)
            .order_by(AuditLog.created_at.asc())
        )
        result = await self.db.scalars(stmt)
        entries = list(result.all())

        if not entries:
            return True, None

        expected_prev_hash: str | None = None
        for entry in entries:
            # 1. Verify previous_hash matches the prior entry's hash
            if entry.previous_hash != expected_prev_hash:
                return False, entry.id

            # 2. Recalculate entry_hash from entry fields
            serialized = _serialize_audit_data(
                entry.action,
                entry.resource_type,
                entry.resource_id,
                entry.payload,
            )
            recalculated = compute_audit_hash(expected_prev_hash, serialized)
            if entry.entry_hash != recalculated:
                return False, entry.id

            expected_prev_hash = entry.entry_hash

        return True, None
