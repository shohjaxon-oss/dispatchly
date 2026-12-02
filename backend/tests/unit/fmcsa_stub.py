"""Test-only deterministic FMCSA stub (never shipped in app/)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.integrations.fmcsa.client import FMCSANetworkError, FMCSARateLimitError
from app.integrations.fmcsa.models import FMCSARecord


class StubFMCSAClient:
    """Deterministic in-memory FMCSA stub for isolated unit tests."""

    def __init__(self) -> None:
        self.active_data: dict[str, Any] = {
            "content": {
                "carrier": {
                    "dotNumber": "429755",
                    "mcNumber": "248762",
                    "legalName": "C.H. ROBINSON COMPANY INC",
                    "dbaName": "C.H. ROBINSON",
                    "allowedToOperate": "Y",
                    "statusCode": "A",
                    "brokerAuthorityStatus": "A",
                    "bondStatus": "ACTIVE",
                    "bondAmount": 75000.0,
                    "bondUnderwriter": "LIBERTY MUTUAL",
                    "safetyRating": "NONE",
                    "telephone": "(952) 937-8500",
                    "phyStreet": "14701 CHARLSON RD",
                    "phyCity": "EDEN PRAIRIE",
                    "phyState": "MN",
                    "phyZip": "55347",
                }
            }
        }
        self.revoked_data: dict[str, Any] = {
            "content": {
                "carrier": {
                    "dotNumber": "999888",
                    "mcNumber": "999888",
                    "legalName": "REVOKED FREIGHT BROKERS LLC",
                    "allowedToOperate": "N",
                    "statusCode": "R",
                    "brokerAuthorityStatus": "I",
                    "bondStatus": "INACTIVE",
                    "bondAmount": 0.0,
                }
            }
        }
        self.insufficient_bond_data: dict[str, Any] = {
            "content": {
                "carrier": {
                    "dotNumber": "111222",
                    "mcNumber": "111222",
                    "legalName": "UNDERBONDED LOGISTICS LLC",
                    "allowedToOperate": "Y",
                    "statusCode": "A",
                    "brokerAuthorityStatus": "A",
                    "bondStatus": "ACTIVE",
                    "bondAmount": 50000.0,
                }
            }
        }

    def _parse_payload(self, payload: dict[str, Any], endpoint: str) -> FMCSARecord:
        c = payload["content"]["carrier"]
        status_code = str(c.get("statusCode") or "").upper()
        op_status = "REVOKED" if status_code == "R" else ("AUTHORIZED" if status_code == "A" else "UNKNOWN")
        addr = ", ".join(p for p in [c.get("phyStreet"), c.get("phyCity"), c.get("phyState"), c.get("phyZip")] if p) or None
        return FMCSARecord(
            dot_number=c.get("dotNumber"),
            mc_number=c.get("mcNumber"),
            legal_name=c.get("legalName", "UNKNOWN"),
            dba_name=c.get("dbaName"),
            allowed_to_operate=c.get("allowedToOperate") == "Y",
            operating_status=op_status,
            operating_type="BROKER" if c.get("brokerAuthorityStatus") == "A" else "CARRIER",
            bond_status=c.get("bondStatus", "UNKNOWN"),
            bond_amount=c.get("bondAmount"),
            bond_underwriter=c.get("bondUnderwriter"),
            safety_rating=c.get("safetyRating", "UNKNOWN"),
            phone=c.get("telephone"),
            physical_address=addr,
            source="fmcsa_qcmobile_fixture",
            endpoint=endpoint,
            retrieved_at=datetime.now(UTC),
            raw_payload=payload,
        )

    async def get_by_mc(self, mc_number: str) -> FMCSARecord | None:
        if mc_number == "TIMEOUT":
            raise FMCSANetworkError("Upstream FMCSA request timed out")
        if mc_number == "RATELIMIT":
            raise FMCSARateLimitError("FMCSA API rate limit exceeded")
        clean = "".join(ch for ch in mc_number if ch.isdigit())
        if clean == "248762":
            return self._parse_payload(self.active_data, f"/carriers/mc/{clean}")
        if clean == "999888":
            return self._parse_payload(self.revoked_data, f"/carriers/mc/{clean}")
        if clean == "111222":
            return self._parse_payload(self.insufficient_bond_data, f"/carriers/mc/{clean}")
        return None

    async def get_by_dot(self, dot_number: str) -> FMCSARecord | None:
        clean = "".join(ch for ch in dot_number if ch.isdigit())
        if clean == "429755":
            return self._parse_payload(self.active_data, f"/carriers/dot/{clean}")
        return None
