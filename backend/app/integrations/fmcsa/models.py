"""Typed data models for official FMCSA responses and records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class FMCSARecord:
    """Standardized entity record retrieved from official FMCSA registry."""

    dot_number: str | None
    mc_number: str | None
    legal_name: str
    dba_name: str | None
    allowed_to_operate: bool
    operating_status: str  # AUTHORIZED, NOT_AUTHORIZED, INACTIVE, REVOKED, UNKNOWN
    operating_type: str  # BROKER, CARRIER, FREIGHT_FORWARDER, UNKNOWN
    bond_status: str  # ACTIVE, INACTIVE, EXPIRED, UNKNOWN
    bond_amount: float | None
    bond_underwriter: str | None
    safety_rating: str  # SATISFACTORY, CONDITIONAL, UNSATISFACTORY, NONE, UNKNOWN
    phone: str | None
    physical_address: str | None
    source: str
    endpoint: str
    retrieved_at: datetime
    raw_payload: dict[str, Any]

    @property
    def is_authorized_broker(self) -> bool:
        """True only if allowed to operate, operating status is AUTHORIZED, and bond is at least $75,000."""
        has_min_bond = self.bond_amount is not None and self.bond_amount >= 75000.0
        return (
            self.allowed_to_operate
            and self.operating_status == "AUTHORIZED"
            and self.bond_status == "ACTIVE"
            and has_min_bond
        )
