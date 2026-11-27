"""Factual fraud and compliance signal evaluation engine (Step 06).

Evaluates verified FMCSA records and contract documents to emit objective,
evidence-grounded signals without opinionated labels or verdicts.
"""

from __future__ import annotations

import re
from typing import Any

from app.integrations.fmcsa.models import FMCSARecord

# Regulatory minimum bond under 49 U.S.C. § 13906 (MAP-21)
REGULATORY_MIN_BOND_USD = 75000.0


def evaluate_signals(
    record: FMCSARecord,
    claimed_name: str | None = None,
    claimed_phone: str | None = None,
    claimed_email: str | None = None,
) -> list[dict[str, Any]]:
    """Evaluates factual compliance and anti-fraud signals against an official FMCSA record."""
    signals: list[dict[str, Any]] = []

    # 1. Operating Authority Status
    if record.operating_status != "AUTHORIZED" or not record.allowed_to_operate:
        signals.append({
            "rule_id": "AUTHORITY_INACTIVE_OR_REVOKED",
            "severity": "critical",
            "title": "Operating Authority Inactive or Revoked",
            "description": (
                f"Official FMCSA record reports operatingStatus='{record.operating_status}' "
                f"and allowedToOperate={record.allowed_to_operate}."
            ),
            "evidence_data": {
                "operating_status": record.operating_status,
                "allowed_to_operate": record.allowed_to_operate,
            },
        })

    # 2. BMC-84 / BMC-85 Financial Security (MAP-21 $75k regulatory minimum)
    if record.bond_status != "ACTIVE":
        signals.append({
            "rule_id": "BOND_INACTIVE_OR_EXPIRED",
            "severity": "critical",
            "title": "Surety Bond or Trust Fund Inactive",
            "description": f"Form BMC-84/85 filing status is '{record.bond_status}', required active.",
            "evidence_data": {"bond_status": record.bond_status},
        })
    elif record.bond_amount is None or record.bond_amount < REGULATORY_MIN_BOND_USD:
        signals.append({
            "rule_id": "BOND_BELOW_STATUTORY_MINIMUM",
            "severity": "critical",
            "title": "Surety Bond Below Statutory Minimum",
            "description": (
                f"Filed bond amount is ${record.bond_amount:,.2f} if present, which is below "
                f"the federally required ${REGULATORY_MIN_BOND_USD:,.2f} under 49 U.S.C. § 13906."
            ),
            "evidence_data": {
                "bond_amount": record.bond_amount,
                "required_minimum": REGULATORY_MIN_BOND_USD,
            },
        })

    # 3. Entity Classification (Brokering under carrier authority)
    if record.operating_type not in ("BROKER", "FREIGHT_FORWARDER"):
        signals.append({
            "rule_id": "OPERATING_TYPE_NOT_BROKER",
            "severity": "warning",
            "title": "Entity Registered as Carrier / Non-Broker",
            "description": (
                f"CarrierOperation in official registry is '{record.operating_type}'. Contracting "
                "freight under carrier authority without broker authority creates double-brokering risk."
            ),
            "evidence_data": {"operating_type": record.operating_type},
        })

    # 4. Safety Rating
    if record.safety_rating in ("CONDITIONAL", "UNSATISFACTORY"):
        signals.append({
            "rule_id": "ADVERSE_SAFETY_RATING",
            "severity": "warning",
            "title": f"Safety Rating: {record.safety_rating}",
            "description": f"Official safety fitness determination is '{record.safety_rating}'.",
            "evidence_data": {"safety_rating": record.safety_rating},
        })

    # 5. Telephone Contact Mismatch
    if claimed_phone and record.phone:
        norm_claimed = re.sub(r"\D", "", claimed_phone)[-10:]
        norm_official = re.sub(r"\D", "", record.phone)[-10:]
        if norm_claimed and norm_official and norm_claimed != norm_official:
            signals.append({
                "rule_id": "PHONE_MISMATCH",
                "severity": "warning",
                "title": "Broker Contact Phone Mismatch",
                "description": (
                    f"Claimed broker phone ({claimed_phone}) differs from telephone number "
                    f"on official DOT filing ({record.phone}). May indicate impersonation."
                ),
                "evidence_data": {
                    "claimed_phone": claimed_phone,
                    "official_phone": record.phone,
                },
            })

    # 6. Legal Name Divergence
    if claimed_name and record.legal_name:
        clean_claimed = re.sub(r"[^a-zA-Z0-9]", "", claimed_name).lower()
        clean_legal = re.sub(r"[^a-zA-Z0-9]", "", record.legal_name).lower()
        clean_dba = re.sub(r"[^a-zA-Z0-9]", "", record.dba_name or "").lower()

        if clean_claimed not in clean_legal and clean_legal not in clean_claimed and (not clean_dba or clean_claimed not in clean_dba):
            signals.append({
                "rule_id": "NAME_MISMATCH",
                "severity": "warning",
                "title": "Broker Entity Name Divergence",
                "description": (
                    f"Claimed name '{claimed_name}' does not match official legal name "
                    f"'{record.legal_name}' or DBA '{record.dba_name or 'N/A'}'."
                ),
                "evidence_data": {
                    "claimed_name": claimed_name,
                    "legal_name": record.legal_name,
                    "dba_name": record.dba_name,
                },
            })

    return signals
