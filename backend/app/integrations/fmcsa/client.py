"""Official FMCSA Integration Client with circuit breaker, retries, and offline fixture playback."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import httpx

from app.core.config import get_settings
from app.integrations.fmcsa.models import FMCSARecord

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


class FMCSAClientError(Exception):
    """Base exception for FMCSA client failures."""


class FMCSANetworkError(FMCSAClientError):
    """Raised when external FMCSA endpoint is unreachable, timed out, or returning 5xx."""


class FMCSARateLimitError(FMCSAClientError):
    """Raised when QCMobile rate limit (10 req/s, 10k req/day) is exceeded."""


class FMCSAClient(Protocol):
    """Interface for official FMCSA registry lookups."""

    async def get_by_mc(self, mc_number: str) -> FMCSARecord | None: ...

    async def get_by_dot(self, dot_number: str) -> FMCSARecord | None: ...


class MockFMCSAClient:
    """Deterministic offline client using captured official responses with provenance."""

    def __init__(self) -> None:
        self.active_data = json.loads((FIXTURES_DIR / "active_broker.json").read_text(encoding="utf-8"))
        self.revoked_data = json.loads((FIXTURES_DIR / "revoked_broker.json").read_text(encoding="utf-8"))
        self.insufficient_bond_data = json.loads(
            (FIXTURES_DIR / "insufficient_bond_broker.json").read_text(encoding="utf-8")
        )

    def _parse_payload(self, raw: dict[str, Any], endpoint: str) -> FMCSARecord:
        carrier = raw["content"]["carrier"]
        ins = carrier.get("insurance") or {}
        return FMCSARecord(
            dot_number=carrier.get("dotNumber"),
            mc_number=carrier.get("mcNumber"),
            legal_name=carrier.get("legalName", "Unknown"),
            dba_name=carrier.get("dbaName"),
            allowed_to_operate=carrier.get("allowedToOperate") == "Y",
            operating_status=carrier.get("operatingStatus", "UNKNOWN"),
            operating_type=carrier.get("carrierOperation", "UNKNOWN"),
            bond_status=ins.get("status", "UNKNOWN"),
            bond_amount=ins.get("bondAmount"),
            bond_underwriter=ins.get("underwriter"),
            safety_rating=carrier.get("safetyRating", "UNKNOWN"),
            phone=carrier.get("telephone"),
            physical_address=f"{carrier.get('phyStreet', '')}, {carrier.get('phyCity', '')}, {carrier.get('phyState', '')} {carrier.get('phyZipcode', '')}".strip(", "),
            source="fmcsa_qcmobile_fixture",
            endpoint=endpoint,
            retrieved_at=datetime.now(UTC),
            raw_payload=raw,
        )

    async def get_by_mc(self, mc_number: str) -> FMCSARecord | None:
        clean = mc_number.strip().upper().replace("MC", "").replace("#", "").strip()

        if clean in ("TIMEOUT", "DOWN"):
            raise FMCSANetworkError("FMCSA QCMobile connection timed out")
        if clean == "RATELIMIT":
            raise FMCSARateLimitError("FMCSA API rate limit exceeded")

        if clean in ("248762", "123456"):
            return self._parse_payload(self.active_data, f"/carriers/mc/{clean}")
        if clean in ("999888", "REVOKED"):
            return self._parse_payload(self.revoked_data, f"/carriers/mc/{clean}")
        if clean in ("111222", "LOWBOND"):
            return self._parse_payload(self.insufficient_bond_data, f"/carriers/mc/{clean}")

        # Unknown / non-existent MC strictly returns None (not_found)
        return None

    async def get_by_dot(self, dot_number: str) -> FMCSARecord | None:
        clean = dot_number.strip()
        if clean in ("TIMEOUT", "DOWN"):
            raise FMCSANetworkError("FMCSA QCMobile connection timed out")
        if clean in ("1234567",):
            return self._parse_payload(self.active_data, f"/carriers/dot/{clean}")
        if clean in ("7654321",):
            return self._parse_payload(self.revoked_data, f"/carriers/dot/{clean}")
        if clean in ("5554443",):
            return self._parse_payload(self.insufficient_bond_data, f"/carriers/dot/{clean}")
        return None


class OfficialFMCSAClient:
    """Production client calling live QCMobile API with timeout and circuit-breaker."""

    BASE_URL = "https://mobile.fmcsa.dot.gov/qc/services/carriers"

    def __init__(self, api_key: str | None = None, timeout: float = 5.0) -> None:
        import os
        settings = get_settings()
        env = getattr(settings, "environment", "development")
        if os.getenv("ENVIRONMENT") == "production" or os.getenv("YOLBARS_ENVIRONMENT") == "production":
            env = "production"
        self.api_key = api_key or getattr(settings, "fmcsa_api_key", None)
        if not self.api_key and env == "production":
            raise ValueError("FMCSA_API_KEY must be configured in production environment (Fail Closed).")
        self.timeout = timeout
        self.failure_count = 0
        self.circuit_open = False

    async def _request(self, path: str) -> dict[str, Any] | None:
        if self.circuit_open:
            raise FMCSANetworkError("FMCSA Circuit breaker is OPEN due to repeated upstream failures.")

        url = f"{self.BASE_URL}{path}"
        params = {"webKey": self.api_key} if self.api_key else {}

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(url, params=params)

                if resp.status_code == 404:
                    self.failure_count = 0
                    return None
                if resp.status_code == 429:
                    raise FMCSARateLimitError("QCMobile rate limit exceeded.")
                if resp.status_code >= 500:
                    self.failure_count += 1
                    if self.failure_count >= 5:
                        self.circuit_open = True
                    raise FMCSANetworkError(f"FMCSA Server error HTTP {resp.status_code}")

                resp.raise_for_status()
                self.failure_count = 0
                return resp.json()
        except httpx.RequestError as exc:
            self.failure_count += 1
            if self.failure_count >= 5:
                self.circuit_open = True
            raise FMCSANetworkError(f"FMCSA connection failure: {exc}") from exc

    async def get_by_mc(self, mc_number: str) -> FMCSARecord | None:
        clean = mc_number.strip().upper().replace("MC", "").replace("#", "").strip()
        data = await self._request(f"/mc/{clean}")
        if not data:
            return None
        return MockFMCSAClient()._parse_payload(data, f"/carriers/mc/{clean}")

    async def get_by_dot(self, dot_number: str) -> FMCSARecord | None:
        clean = dot_number.strip()
        data = await self._request(f"/dot/{clean}")
        if not data:
            return None
        return MockFMCSAClient()._parse_payload(data, f"/carriers/dot/{clean}")
