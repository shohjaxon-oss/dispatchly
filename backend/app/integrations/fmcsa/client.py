"""Official FMCSA Broker & Carrier Registry Client (DOT Socrata Open Data + QCMobile)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol

import httpx

from app.core.config import get_settings
from app.integrations.fmcsa.models import FMCSARecord


class FMCSAClient(Protocol):
    """Protocol for FMCSA data source adapters."""

    async def get_by_mc(self, mc_number: str) -> FMCSARecord | None: ...

    async def get_by_dot(self, dot_number: str) -> FMCSARecord | None: ...


class FMCSAClientError(Exception):
    """Base error raised when FMCSA API fails due to network timeout, 5xx, or invalid auth."""


class FMCSANetworkError(FMCSAClientError):
    """Raised on network or 5xx error from FMCSA."""


class FMCSARateLimitError(FMCSAClientError):
    """Raised on HTTP 429 rate limiting from FMCSA."""


def _clean_digits(raw: str) -> str:
    digits = "".join(c for c in raw if c.isdigit())
    if not digits:
        raise ValueError(f"Invalid FMCSA identifier: {raw}")
    return digits


def _map_socrata_record(row: dict[str, Any], endpoint: str) -> FMCSARecord:
    status_code = str(row.get("status_code") or "").upper()
    if status_code == "A":
        operating_status = "AUTHORIZED"
        allowed = True
    elif status_code in ("I", "N"):
        operating_status = "INACTIVE"
        allowed = False
    else:
        operating_status = "UNKNOWN"
        allowed = False

    op_raw = str(row.get("carrier_operation") or row.get("entity_type") or "").upper()
    if "B" in op_raw or "BROKER" in op_raw:
        operating_type = "BROKER"
    elif op_raw:
        operating_type = "CARRIER"
    else:
        operating_type = "UNKNOWN"

    docket = str(row.get("docket_number") or "").strip()
    mc_digits = "".join(c for c in docket if c.isdigit()) if docket else None

    addr_parts = [
        str(row.get("phy_street") or "").strip(),
        str(row.get("phy_city") or "").strip(),
        str(row.get("phy_state") or "").strip(),
        str(row.get("phy_zip") or "").strip(),
    ]
    physical_address = ", ".join(p for p in addr_parts if p) or None

    return FMCSARecord(
        dot_number=str(row.get("dot_number")).strip() if row.get("dot_number") else None,
        mc_number=mc_digits or None,
        legal_name=str(row.get("legal_name") or "UNKNOWN"),
        dba_name=str(row.get("dba_name")).strip() if row.get("dba_name") else None,
        allowed_to_operate=allowed,
        operating_status=operating_status,
        operating_type=operating_type,
        bond_status="UNKNOWN",
        bond_amount=None,
        bond_underwriter=None,
        safety_rating=str(row.get("safety_rating") or "UNKNOWN").upper(),
        phone=str(row.get("phone")).strip() if row.get("phone") else None,
        physical_address=physical_address,
        source="fmcsa_dot_socrata",
        endpoint=endpoint,
        retrieved_at=datetime.now(UTC),
        raw_payload=row,
    )


def _map_qcmobile_record(payload: dict[str, Any], endpoint: str) -> FMCSARecord:
    content = payload.get("content", payload)
    carrier = content.get("carrier", content) if isinstance(content, dict) else {}
    if not isinstance(carrier, dict):
        carrier = {}

    allowed_raw = str(carrier.get("allowedToOperate") or "").upper()
    status_code = str(carrier.get("statusCode") or "").upper()
    allowed = allowed_raw == "Y" or status_code == "A"
    if allowed:
        operating_status = "AUTHORIZED"
    elif allowed_raw == "N":
        operating_status = "NOT_AUTHORIZED"
    else:
        operating_status = "UNKNOWN"

    broker_auth = str(carrier.get("brokerAuthorityStatus") or "").upper()
    common_auth = str(carrier.get("commonAuthorityStatus") or "").upper()
    if broker_auth == "A":
        operating_type = "BROKER"
    elif common_auth == "A":
        operating_type = "CARRIER"
    else:
        operating_type = "UNKNOWN"

    bond_status = "ACTIVE" if str(carrier.get("bipdInsuranceOnFile") or "") == "Y" else "UNKNOWN"
    mc_val = carrier.get("mcNumber") or carrier.get("docketNumber")

    return FMCSARecord(
        dot_number=str(carrier.get("dotNumber")) if carrier.get("dotNumber") else None,
        mc_number=str(mc_val) if mc_val else None,
        legal_name=str(carrier.get("legalName") or "UNKNOWN"),
        dba_name=str(carrier.get("dbaName")) if carrier.get("dbaName") else None,
        allowed_to_operate=allowed,
        operating_status=operating_status,
        operating_type=operating_type,
        bond_status=bond_status,
        bond_amount=None,
        bond_underwriter=None,
        safety_rating=str(carrier.get("safetyRating") or "UNKNOWN").upper(),
        phone=str(carrier.get("telephone")) if carrier.get("telephone") else None,
        physical_address=None,
        source="fmcsa_qcmobile",
        endpoint=endpoint,
        retrieved_at=datetime.now(UTC),
        raw_payload=payload,
    )


class OfficialFMCSAClient:
    """Live FMCSA adapter querying official DOT Socrata Open Data (and optional QCMobile)."""

    SOCRATA_URL = "https://data.transportation.gov/resource/az4n-8mr2.json"
    QCMOBILE_BASE_URL = "https://mobile.fmcsa.dot.gov/qc/services"

    def __init__(
        self,
        web_key: str | None = None,
        socrata_app_token: str | None = None,
        timeout: float = 10.0,
    ) -> None:
        settings = get_settings()
        self.web_key = web_key if web_key is not None else settings.fmcsa_web_key
        self.socrata_app_token = (
            socrata_app_token if socrata_app_token is not None else settings.fmcsa_socrata_app_token
        )
        self.timeout = timeout

    async def _query_socrata(self, where_clause: str) -> FMCSARecord | None:
        headers: dict[str, str] = {"Accept": "application/json"}
        if self.socrata_app_token:
            headers["X-App-Token"] = self.socrata_app_token
        params = {"$where": where_clause, "$limit": "1"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(self.SOCRATA_URL, params=params, headers=headers)
                if resp.status_code == 429:
                    raise FMCSARateLimitError("DOT Socrata rate limit exceeded")
                if resp.status_code >= 500:
                    raise FMCSANetworkError(f"DOT Socrata HTTP {resp.status_code}")
                resp.raise_for_status()
                rows = resp.json()
        except FMCSAClientError:
            raise
        except httpx.HTTPError as exc:
            raise FMCSANetworkError(f"DOT Socrata request failed: {exc}") from exc

        if not isinstance(rows, list) or not rows:
            return None
        return _map_socrata_record(rows[0], endpoint=f"{self.SOCRATA_URL}?$where={where_clause}")

    async def _query_qcmobile(self, path: str) -> FMCSARecord | None:
        if not self.web_key:
            return None
        url = f"{self.QCMOBILE_BASE_URL}{path}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(url, params={"webKey": self.web_key})
                if resp.status_code == 404:
                    return None
                if resp.status_code == 429:
                    raise FMCSARateLimitError("FMCSA QCMobile rate limit exceeded")
                if resp.status_code in (401, 403) or resp.status_code >= 500:
                    raise FMCSANetworkError(f"FMCSA QCMobile HTTP {resp.status_code}")
                resp.raise_for_status()
                data = resp.json()
                if not isinstance(data, dict):
                    return None
                return _map_qcmobile_record(data, endpoint=path)
        except FMCSAClientError:
            raise
        except httpx.HTTPError as exc:
            raise FMCSANetworkError(f"FMCSA QCMobile request failed: {exc}") from exc

    async def get_by_mc(self, mc_number: str) -> FMCSARecord | None:
        """Query official FMCSA registries by MC/docket number."""
        clean = _clean_digits(mc_number)
        if self.web_key:
            try:
                qc = await self._query_qcmobile(f"/carriers/docket-number/{clean}")
                if qc is not None:
                    return qc
            except FMCSAClientError:
                pass
        return await self._query_socrata(f"docket_number='MC{clean}' OR docket_number='{clean}'")

    async def get_by_dot(self, dot_number: str) -> FMCSARecord | None:
        """Query official FMCSA registries by USDOT number."""
        clean = _clean_digits(dot_number)
        if self.web_key:
            try:
                qc = await self._query_qcmobile(f"/carriers/{clean}")
                if qc is not None:
                    return qc
            except FMCSAClientError:
                pass
        return await self._query_socrata(f"dot_number='{clean}'")
