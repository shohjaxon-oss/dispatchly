"""Application configuration — production startup refuses if any secret is placeholder/too short."""

from __future__ import annotations

import sys
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_SUBSTRINGS = (
    "changeme",
    "placeholder",
    "secret",
    "example",
    "your-",
    "CHANGE",
    "PLACEHOLDER",
)
_MIN_SECRET_LEN = 32


def _is_placeholder(value: str) -> bool:
    """Return True when the value looks like a placeholder."""
    low = value.lower()
    return any(p in low for p in _PLACEHOLDER_SUBSTRINGS) or len(value) < _MIN_SECRET_LEN


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="YOLBARS_",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────────────────────────────
    app_name: str = "YOLBARS Dispatch Platform"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    api_prefix: str = "/v1"
    log_level: str = "INFO"

    # ── Secrets ───────────────────────────────────────────────────────────────
    # Must be ≥32 chars and not look like a placeholder in production.
    jwt_secret_key: str = Field(
        default="CHANGE_ME_IN_PRODUCTION_min32chars_xxxx",
        description="HS256 signing secret (dev fallback only).",
    )
    db_encryption_key: str = Field(
        default="CHANGE_ME_IN_PRODUCTION_min32chars_yyyy",
        description="Fernet key for field-level encryption.",
    )

    # ── Database ──────────────────────────────────────────────────────────────
    database_url: str = Field(
        default="postgresql+asyncpg://yolbars_app:yolbars_pass@localhost:5432/yolbars",
    )
    database_pool_size: int = 10
    database_max_overflow: int = 20
    database_pool_timeout: int = 30

    # ── Redis ─────────────────────────────────────────────────────────────────
    redis_url: str = Field(default="redis://localhost:6379/0")

    # ── Auth / JWKS ───────────────────────────────────────────────────────────
    # Set YOLBARS_JWKS_URL to Supabase/Auth0/self-hosted JWKS endpoint.
    # When set, the backend verifies tokens via JWKS instead of the local secret.
    jwks_url: str | None = None
    jwt_algorithm: Literal["HS256", "RS256", "ES256"] = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 30

    # ── Rate limiting ─────────────────────────────────────────────────────────
    rate_limit_per_minute: int = 120
    rate_limit_burst: int = 20

    # ── CORS ─────────────────────────────────────────────────────────────────
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:3000",
    ]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """Parse CORS origins from env var which may be JSON list string or comma‑separated."""
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            v = v.strip()
            # Try JSON list
            try:
                import json
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [str(item) for item in parsed]
            except Exception:
                pass
            # Fallback: split on commas and strip brackets
            v = v.strip("[]")
            return [origin.strip().strip("'\"") for origin in v.split(",") if origin.strip()]
        return ["http://localhost:5173", "http://localhost:3000"]

    # ── Email ─────────────────────────────────────────────────────────────────
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@yolbars.app"
    smtp_tls: bool = False
    inbound_webhook_secret: str = ""
    inbound_email_domain: str = "in.dispatchly.app"
    inbound_webhook_max_age_seconds: int = 300

    # ── OCR & LLM Extraction ──────────────────────────────────────────────────
    tesseract_cmd: str = "tesseract"
    pdftoppm_cmd: str = "pdftoppm"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_zdr_enabled: bool = True

    # ── External Integrations (FMCSA, EIA, OSRM, Telegram) ────────────────────
    fmcsa_web_key: str = ""
    fmcsa_socrata_app_token: str = ""
    eia_api_key: str = ""
    osrm_base_url: str = ""
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""

    # ── Storage (MinIO / S3) ──────────────────────────────────────────────────
    s3_endpoint_url: str | None = None
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_bucket_name: str = "yolbars-uploads"
    s3_region: str = "us-east-1"

    # ── Feature flags ─────────────────────────────────────────────────────────
    feature_mfa_required: bool = False
    feature_audit_enabled: bool = True
    feature_outbox_enabled: bool = True

    # ── Telemetry ─────────────────────────────────────────────────────────────
    otel_exporter_otlp_endpoint: str | None = None
    otel_service_name: str = "yolbars-api"

    @field_validator("jwt_secret_key", "db_encryption_key", mode="after")
    @classmethod
    def validate_secrets(cls, v: str) -> str:
        """Reject placeholder secrets in production via model_validator below."""
        return v

    @model_validator(mode="after")
    def reject_placeholder_secrets_in_production(self) -> Settings:
        """Raise at startup if production settings contain placeholder secrets."""
        if self.environment == "production":
            bad: list[str] = []
            if _is_placeholder(self.jwt_secret_key):
                bad.append("YOLBARS_JWT_SECRET_KEY")
            if _is_placeholder(self.db_encryption_key):
                bad.append("YOLBARS_DB_ENCRYPTION_KEY")
            if bad:
                print(
                    f"[YOLBARS] FATAL: placeholder secrets detected in production: {bad}. "
                    "Set real values in environment variables and restart.",
                    file=sys.stderr,
                )
                sys.exit(1)
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton (safe for FastAPI Depends)."""
    return Settings()
