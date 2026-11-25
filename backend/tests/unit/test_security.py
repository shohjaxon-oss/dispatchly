"""Unit tests for security utilities — JWT + password + audit hash."""

from __future__ import annotations

import pytest
from jose import JWTError


def test_password_hash_and_verify() -> None:
    from app.core.security import hash_password, verify_password

    hashed = hash_password("MyP@ssw0rd")
    assert verify_password("MyP@ssw0rd", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_access_token_roundtrip() -> None:
    from app.core.security import create_access_token, decode_token

    token = create_access_token("user-123", org_id="org-456", role="dispatcher")
    payload = decode_token(token)

    assert payload["sub"] == "user-123"
    assert payload["org"] == "org-456"
    assert payload["role"] == "dispatcher"
    assert payload["type"] == "access"


def test_refresh_token_type() -> None:
    from app.core.security import create_refresh_token, decode_token

    token = create_refresh_token("user-123", org_id="org-456")
    payload = decode_token(token)
    assert payload["type"] == "refresh"


def test_invalid_token_raises() -> None:
    from app.core.security import decode_token

    with pytest.raises(JWTError):
        decode_token("not.a.real.token")


def test_audit_hash_chain() -> None:
    from app.core.security import compute_audit_hash

    h1 = compute_audit_hash(None, b"entry1")
    h2 = compute_audit_hash(h1, b"entry2")
    h3 = compute_audit_hash(h2, b"entry3")

    # Each hash is unique
    assert len({h1, h2, h3}) == 3

    # Same inputs → same hash (deterministic)
    assert compute_audit_hash(h2, b"entry3") == h3

    # Tamper detection: changing previous_hash breaks chain
    assert compute_audit_hash("tampered", b"entry3") != h3


def test_idempotency_key_validation() -> None:
    from app.core.security import is_valid_idempotency_key

    assert is_valid_idempotency_key("a" * 16) is True
    assert is_valid_idempotency_key("valid-key-123_abc.XYZ" * 2) is True
    assert is_valid_idempotency_key("short") is False   # too short
    assert is_valid_idempotency_key("a" * 129) is False  # too long
    assert is_valid_idempotency_key("invalid key!") is False  # space
