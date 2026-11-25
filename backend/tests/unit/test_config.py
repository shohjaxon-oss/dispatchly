"""Unit tests for config — verify production startup refusal."""

from __future__ import annotations

import pytest


def test_config_loads_in_dev() -> None:
    """Settings must load without error in development mode."""
    from app.core.config import Settings

    s = Settings(environment="development")
    assert s.environment == "development"
    assert s.api_prefix == "/v1"


def test_production_refuses_placeholder_jwt_secret(monkeypatch) -> None:  # noqa: ANN001
    """Production startup must exit(1) when jwt_secret_key is placeholder."""
    import sys
    from app.core.config import Settings

    with pytest.raises(SystemExit) as exc_info:
        Settings(
            environment="production",
            jwt_secret_key="changeme_placeholder_too_short",
            db_encryption_key="another_valid_long_key_32chars_xxxx",
        )
    assert exc_info.value.code == 1


def test_production_refuses_placeholder_enc_key() -> None:
    """Production startup must exit(1) when db_encryption_key is placeholder."""
    from app.core.config import Settings

    with pytest.raises(SystemExit) as exc_info:
        Settings(
            environment="production",
            jwt_secret_key="valid_long_jwt_secret_key_32chars_xxx",
            db_encryption_key="changeme_this_is_a_placeholder_key",
        )
    assert exc_info.value.code == 1


def test_production_accepts_valid_secrets() -> None:
    """Production startup must succeed with strong, non-placeholder secrets."""
    from app.core.config import Settings

    s = Settings(
        environment="production",
        jwt_secret_key="a" * 48,
        db_encryption_key="b" * 48,
    )
    assert s.environment == "production"
