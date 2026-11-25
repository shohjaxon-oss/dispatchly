"""Security utilities — JWT encode/decode, password hashing."""

from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from jose import jwt
from passlib.context import CryptContext

from app.core.config import Settings, get_settings

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Password ──────────────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


# ── JWT ───────────────────────────────────────────────────────────────────────

def _settings() -> Settings:
    return get_settings()


def create_access_token(
    subject: str,
    *,
    org_id: str,
    role: str,
    mfa_level: int = 0,
    extra: dict[str, Any] | None = None,
) -> str:
    settings = _settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "org": org_id,
        "role": role,
        "mfa": mfa_level,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_token_expire_minutes),
        "type": "access",
    }
    if extra:
        payload.update(extra)
    return cast(str, jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm))


def create_refresh_token(subject: str, *, org_id: str) -> str:
    settings = _settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "org": org_id,
        "iat": now,
        "exp": now + timedelta(days=settings.jwt_refresh_token_expire_days),
        "type": "refresh",
    }
    return cast(str, jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm))


def decode_token(token: str) -> dict[str, Any]:
    """Decode and verify a JWT. Raises JWTError on failure."""
    settings = _settings()
    return cast(
        dict[str, Any],
        jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        ),
    )


# ── Audit chain hash ──────────────────────────────────────────────────────────

def compute_audit_hash(previous_hash: str | None, entry_data: bytes) -> str:
    """HMAC-SHA256 chain link for the audit log."""
    settings = _settings()
    key = settings.jwt_secret_key.encode()
    msg = (previous_hash or "GENESIS").encode() + entry_data
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


# ── Idempotency key validation ────────────────────────────────────────────────

def is_valid_idempotency_key(key: str) -> bool:
    """Idempotency key must be 16-128 URL-safe characters."""
    if not (16 <= len(key) <= 128):
        return False
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")
    return all(c in allowed for c in key)
