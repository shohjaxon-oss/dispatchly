"""Broker Verification Service with provenance tracking, caching, and supervisor manual override."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.integrations.fmcsa.client import (
    FMCSAClient,
    FMCSAClientError,
    MockFMCSAClient,
    OfficialFMCSAClient,
)
from app.models.domain import Broker
from app.models.verification import BrokerVerification, VerificationSignal
from app.services.audit_service import AuditService
from app.services.verification.signals import evaluate_signals


class VerificationService:
    """Orchestrates official registry verification, cache TTL, and signals emission."""

    def __init__(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        fmcsa_client: FMCSAClient | None = None,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.fmcsa_client = fmcsa_client or MockFMCSAClient()

    async def get_latest_verification(self, broker_id: uuid.UUID) -> BrokerVerification | None:
        """Fetch the most recent immutable verification snapshot for a broker."""
        stmt = (
            select(BrokerVerification)
            .options(selectinload(BrokerVerification.signals))
            .where(
                BrokerVerification.broker_id == broker_id,
                BrokerVerification.organization_id == self.organization_id,
            )
            .order_by(desc(BrokerVerification.retrieved_at))
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalars().first()

    async def get_verification_history(self, broker_id: uuid.UUID) -> list[BrokerVerification]:
        """Fetch full audit history of all verifications performed on this broker."""
        stmt = (
            select(BrokerVerification)
            .options(selectinload(BrokerVerification.signals))
            .where(
                BrokerVerification.broker_id == broker_id,
                BrokerVerification.organization_id == self.organization_id,
            )
            .order_by(desc(BrokerVerification.retrieved_at))
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def verify_broker(
        self,
        broker_id: uuid.UUID,
        force_refresh: bool = False,
    ) -> BrokerVerification:
        """Performs official FMCSA verification with provenance, caching, and signals emission."""
        # 1. Fetch broker
        broker = await self.db.get(Broker, broker_id)
        if not broker or broker.organization_id != self.organization_id:
            raise ValueError("Broker not found")

        # 2. Check cache unless force_refresh
        latest = await self.get_latest_verification(broker_id)
        now = datetime.now(UTC)
        if latest and not force_refresh:
            age_seconds = (now - latest.retrieved_at).total_seconds()
            if age_seconds < latest.ttl_seconds and not latest.is_manual_override:
                return latest

        # 3. Perform official lookup
        status = "unknown"
        record = None
        source_name = "fmcsa_qcmobile"
        endpoint = f"/carriers/mc/{broker.mc_number}" if broker.mc_number else f"/carriers/dot/{broker.dot_number}"

        try:
            if broker.mc_number:
                record = await self.fmcsa_client.get_by_mc(broker.mc_number)
            elif broker.dot_number:
                record = await self.fmcsa_client.get_by_dot(broker.dot_number)
            else:
                status = "not_found"

            if record:
                status = "verified" if record.is_authorized_broker else "not_authorized"
                source_name = record.source
                endpoint = record.endpoint
            elif status != "not_found":
                status = "not_found"

        except FMCSAClientError:
            status = "error"
            record = None

        # 4. Evaluate signals
        raw_signals = []
        if record:
            raw_signals = evaluate_signals(
                record=record,
                claimed_name=broker.name,
                claimed_phone=getattr(broker, "phone", None),
                claimed_email=getattr(broker, "email", None),
            )

        # 5. Persist immutable verification snapshot
        verification = BrokerVerification(
            organization_id=self.organization_id,
            broker_id=broker_id,
            status=status,
            legal_name=record.legal_name if record else broker.name,
            dba_name=record.dba_name if record else None,
            mc_number=record.mc_number if record else broker.mc_number,
            dot_number=record.dot_number if record else broker.dot_number,
            authority_status=record.operating_status if record else "UNKNOWN",
            operating_type=record.operating_type if record else "UNKNOWN",
            bond_status=record.bond_status if record else "UNKNOWN",
            bond_amount=record.bond_amount if record else None,
            bond_underwriter=record.bond_underwriter if record else None,
            safety_rating=record.safety_rating if record else "UNKNOWN",
            source=source_name,
            endpoint=endpoint,
            retrieved_at=now,
            raw_payload=record.raw_payload if record else {},
            ttl_seconds=86400,
        )
        self.db.add(verification)
        await self.db.flush()

        for s in raw_signals:
            sig = VerificationSignal(
                organization_id=self.organization_id,
                verification_id=verification.id,
                rule_id=s["rule_id"],
                severity=s["severity"],
                title=s["title"],
                description=s["description"],
                evidence_data=s["evidence_data"],
            )
            self.db.add(sig)

        # Synchronize verification status on broker domain model
        has_critical = any(s["severity"] == "critical" for s in raw_signals)
        has_warning = any(s["severity"] == "warning" for s in raw_signals)
        if status in ("not_found", "error", "unknown") or has_critical:
            broker.verification_status = "dnu"
            broker.dnu_reason = f"FMCSA Status: {status.upper()} ({len(raw_signals)} signal(s) detected)"
        elif has_warning or status == "not_authorized":
            broker.verification_status = "warning"
            broker.dnu_reason = None
        else:
            broker.verification_status = "verified"
            broker.dnu_reason = None

        broker.verified_at = now

        await self.db.commit()
        # Reload with signals
        return (await self.get_latest_verification(broker_id)) or verification

    async def manual_override(
        self,
        broker_id: uuid.UUID,
        status: str,
        reason: str,
        user_id: uuid.UUID,
    ) -> BrokerVerification:
        """Supervisor override of broker verification with permanent audit logging."""
        broker = await self.db.get(Broker, broker_id)
        if not broker or broker.organization_id != self.organization_id:
            raise ValueError("Broker not found")

        now = datetime.now(UTC)
        override_record = BrokerVerification(
            organization_id=self.organization_id,
            broker_id=broker_id,
            status=status,
            legal_name=broker.name,
            mc_number=broker.mc_number,
            dot_number=broker.dot_number,
            authority_status="OVERRIDDEN",
            operating_type="BROKER",
            bond_status="OVERRIDDEN",
            safety_rating="UNKNOWN",
            source="manual_override",
            endpoint="/v1/brokers/override",
            retrieved_at=now,
            raw_payload={"override_reason": reason, "previous_status": broker.verification_status},
            is_manual_override=True,
            override_reason=reason,
            overridden_by_id=user_id,
            overridden_at=now,
        )
        self.db.add(override_record)

        # Audit log
        audit = AuditService(self.db)
        await audit.log_action(
            organization_id=self.organization_id,
            actor_id=user_id,
            action="broker_verification.overridden",
            resource_type="broker",
            resource_id=str(broker_id),
            payload={"status": status, "reason": reason},
        )

        broker.verification_status = status
        broker.verified_at = now
        if status == "dnu":
            broker.dnu_reason = reason
        else:
            broker.dnu_reason = None
        await self.db.commit()
        return override_record
