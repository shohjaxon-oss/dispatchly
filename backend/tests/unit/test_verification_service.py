"""Unit tests for Broker Verification Service and Signals Engine (Step 06)."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from tests.unit.fmcsa_stub import StubFMCSAClient as MockFMCSAClient
from app.integrations.fmcsa.models import FMCSARecord
from app.models.domain import Broker
from app.models.verification import BrokerVerification
from app.services.verification.service import VerificationService
from app.services.verification.signals import evaluate_signals


class TestVerificationSignalsEngine:
    def test_evaluate_signals_active_broker(self):
        fmcsa = MockFMCSAClient()
        record = fmcsa._parse_payload(fmcsa.active_data, "/test")
        signals = evaluate_signals(record, claimed_name="C.H. Robinson", claimed_phone="(952) 937-8500")
        assert len(signals) == 0

    def test_evaluate_signals_revoked_authority_and_inactive_bond(self):
        fmcsa = MockFMCSAClient()
        record = fmcsa._parse_payload(fmcsa.revoked_data, "/test")
        signals = evaluate_signals(record)
        rule_ids = {s["rule_id"] for s in signals}
        assert "AUTHORITY_INACTIVE_OR_REVOKED" in rule_ids
        assert "BOND_INACTIVE_OR_EXPIRED" in rule_ids

    def test_evaluate_signals_subpar_bond_under_75k(self):
        fmcsa = MockFMCSAClient()
        record = fmcsa._parse_payload(fmcsa.insufficient_bond_data, "/test")
        signals = evaluate_signals(record)
        rule_ids = {s["rule_id"] for s in signals}
        assert "BOND_BELOW_STATUTORY_MINIMUM" in rule_ids

    def test_evaluate_signals_phone_and_name_mismatch(self):
        fmcsa = MockFMCSAClient()
        record = fmcsa._parse_payload(fmcsa.active_data, "/test")
        signals = evaluate_signals(
            record,
            claimed_name="Totally Different Broker Corp",
            claimed_phone="555-123-4567",
        )
        rule_ids = {s["rule_id"] for s in signals}
        assert "PHONE_MISMATCH" in rule_ids
        assert "NAME_MISMATCH" in rule_ids


class TestVerificationService:
    @pytest.fixture
    def org_id(self):
        return uuid.uuid4()

    @pytest.mark.asyncio
    async def test_verify_active_broker_success(self, org_id):
        broker_id = uuid.uuid4()
        broker = Broker(
            id=broker_id,
            organization_id=org_id,
            name="C.H. ROBINSON COMPANY INC",
            mc_number="248762",
            dot_number="1234567",
            verification_status="unknown",
        )

        db = AsyncMock()
        db.get.return_value = broker
        exec_mock = MagicMock()
        exec_mock.scalars.return_value.first.return_value = None
        db.execute.return_value = exec_mock

        svc = VerificationService(db=db, organization_id=org_id, fmcsa_client=MockFMCSAClient())
        result = await svc.verify_broker(broker_id=broker_id)

        assert result.status == "verified"
        assert result.mc_number == "248762"
        assert result.bond_amount == 75000.0
        assert broker.verification_status == "verified"

    @pytest.mark.asyncio
    async def test_verify_revoked_broker(self, org_id):
        broker_id = uuid.uuid4()
        broker = Broker(
            id=broker_id,
            organization_id=org_id,
            name="Suspicious Freight LLC",
            mc_number="999888",
            verification_status="unknown",
        )

        db = AsyncMock()
        db.get.return_value = broker
        exec_mock = MagicMock()
        exec_mock.scalars.return_value.first.return_value = None
        db.execute.return_value = exec_mock

        svc = VerificationService(db=db, organization_id=org_id, fmcsa_client=MockFMCSAClient())
        result = await svc.verify_broker(broker_id=broker_id)

        assert result.status == "not_authorized"
        assert broker.verification_status in ("warning", "dnu")

    @pytest.mark.asyncio
    async def test_verify_unknown_broker_returns_not_found(self, org_id):
        broker_id = uuid.uuid4()
        broker = Broker(
            id=broker_id,
            organization_id=org_id,
            name="Non-existent Broker",
            mc_number="000000",
            verification_status="unknown",
        )

        db = AsyncMock()
        db.get.return_value = broker
        exec_mock = MagicMock()
        exec_mock.scalars.return_value.first.return_value = None
        db.execute.return_value = exec_mock

        svc = VerificationService(db=db, organization_id=org_id, fmcsa_client=MockFMCSAClient())
        result = await svc.verify_broker(broker_id=broker_id)

        assert result.status == "not_found"
        assert broker.verification_status == "dnu"

    @pytest.mark.asyncio
    async def test_supervisor_manual_override(self, org_id):
        broker_id = uuid.uuid4()
        user_id = uuid.uuid4()
        broker = Broker(
            id=broker_id,
            organization_id=org_id,
            name="Manual Review Broker",
            mc_number="123456",
            verification_status="dnu",
        )

        db = AsyncMock()
        db.get.return_value = broker
        db.scalar.return_value = None

        svc = VerificationService(db=db, organization_id=org_id)
        override = await svc.manual_override(
            broker_id=broker_id,
            status="verified",
            reason="Verified via direct banking trade reference and shipper endorsement",
            user_id=user_id,
        )

        assert override.is_manual_override is True
        assert override.status == "verified"
        assert override.overridden_by_id == user_id
