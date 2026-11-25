"""Unit tests for TOTP (RFC 6238) MFA implementation."""

from __future__ import annotations

import pyotp
from app.core.security import generate_totp_secret, get_totp_uri, verify_totp


def test_generate_totp_secret() -> None:
    secret = generate_totp_secret()
    assert isinstance(secret, str)
    assert len(secret) == 32
    # Base32 characters only
    allowed = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")
    assert all(c in allowed for c in secret)


def test_verify_totp_success() -> None:
    secret = generate_totp_secret()
    totp = pyotp.TOTP(secret)
    current_code = totp.now()

    assert verify_totp(secret, current_code) is True


def test_verify_totp_wrong_code() -> None:
    secret = generate_totp_secret()
    assert verify_totp(secret, "000000") is False
    assert verify_totp(secret, "999999") is False


def test_verify_totp_invalid_input() -> None:
    secret = generate_totp_secret()
    assert verify_totp(secret, "") is False
    assert verify_totp(secret, "12345") is False   # too short
    assert verify_totp(secret, "1234567") is False  # too long
    assert verify_totp(secret, "abcdef") is False   # not digits


def test_get_totp_uri() -> None:
    secret = generate_totp_secret()
    uri = get_totp_uri(secret, email="dispatcher@yolbars.app", issuer="YOLBARS")
    assert uri.startswith("otpauth://totp/")
    assert "YOLBARS" in uri
    assert "dispatcher%40yolbars.app" in uri or "dispatcher@yolbars.app" in uri
    assert f"secret={secret}" in uri
