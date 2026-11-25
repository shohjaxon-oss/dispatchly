"""Unit tests for Audit Log hash chaining and tamper detection."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.core.security import compute_audit_hash
from app.models.audit import AuditLog
from app.services.audit_service import AuditService, _serialize_audit_data


def test_serialize_audit_data_deterministic() -> None:
    """Serialization must be key-order independent."""
    p1 = {"b": 2, "a": 1, "nested": {"y": 20, "x": 10}}
    p2 = {"a": 1, "b": 2, "nested": {"x": 10, "y": 20}}

    s1 = _serialize_audit_data("update", "load", "123", p1)
    s2 = _serialize_audit_data("update", "load", "123", p2)
    assert s1 == s2


def test_hash_chain_genesis_and_links() -> None:
    """Manual chain calculation must link consecutive entries."""
    org_id = uuid.uuid4()

    # Genesis entry
    d1 = _serialize_audit_data("create", "org", str(org_id), {"name": "Org 1"})
    h1 = compute_audit_hash(None, d1)

    # Second entry links to h1
    d2 = _serialize_audit_data("invite", "user", "user-1", {"role": "dispatcher"})
    h2 = compute_audit_hash(h1, d2)

    # Third entry links to h2
    d3 = _serialize_audit_data("book", "load", "load-100", {"rate": 2500})
    h3 = compute_audit_hash(h2, d3)

    assert len({h1, h2, h3}) == 3
    assert compute_audit_hash(h1, d2) == h2


@pytest.mark.asyncio
async def test_verify_chain_positive() -> None:
    """Verify chain returns (True, None) when all hashes are valid."""
    org_id = uuid.uuid4()
    entry1_id = uuid.uuid4()
    entry2_id = uuid.uuid4()

    d1 = _serialize_audit_data("create", "org", str(org_id), {"name": "Test"})
    h1 = compute_audit_hash(None, d1)

    d2 = _serialize_audit_data("update", "org", str(org_id), {"name": "Updated"})
    h2 = compute_audit_hash(h1, d2)

    e1 = AuditLog(
        id=entry1_id,
        organization_id=org_id,
        action="create",
        resource_type="org",
        resource_id=str(org_id),
        payload={"name": "Test"},
        previous_hash=None,
        entry_hash=h1,
    )
    e2 = AuditLog(
        id=entry2_id,
        organization_id=org_id,
        action="update",
        resource_type="org",
        resource_id=str(org_id),
        payload={"name": "Updated"},
        previous_hash=h1,
        entry_hash=h2,
    )

    mock_db = AsyncMock()
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [e1, e2]
    mock_db.scalars.return_value = mock_scalars

    service = AuditService(mock_db)
    is_valid, broken_id = await service.verify_chain(org_id)
    assert is_valid is True
    assert broken_id is None


@pytest.mark.asyncio
async def test_verify_chain_tamper_detection() -> None:
    """Verify chain returns (False, broken_id) when an entry payload is tampered with."""
    org_id = uuid.uuid4()
    entry1_id = uuid.uuid4()
    entry2_id = uuid.uuid4()

    d1 = _serialize_audit_data("create", "org", str(org_id), {"name": "Test"})
    h1 = compute_audit_hash(None, d1)

    d2 = _serialize_audit_data("update", "org", str(org_id), {"name": "Legit"})
    h2 = compute_audit_hash(h1, d2)

    e1 = AuditLog(
        id=entry1_id,
        organization_id=org_id,
        action="create",
        resource_type="org",
        resource_id=str(org_id),
        payload={"name": "Test"},
        previous_hash=None,
        entry_hash=h1,
    )
    # Attacker modified payload from "Legit" to "Malicious" without re-signing hash
    e2 = AuditLog(
        id=entry2_id,
        organization_id=org_id,
        action="update",
        resource_type="org",
        resource_id=str(org_id),
        payload={"name": "Malicious"},  # Tampered!
        previous_hash=h1,
        entry_hash=h2,
    )

    mock_db = AsyncMock()
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [e1, e2]
    mock_db.scalars.return_value = mock_scalars

    service = AuditService(mock_db)
    is_valid, broken_id = await service.verify_chain(org_id)
    assert is_valid is False
    assert broken_id == entry2_id
