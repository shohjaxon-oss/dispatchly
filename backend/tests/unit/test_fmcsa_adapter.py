"""Contract tests for official FMCSA Integration Adapter."""

from __future__ import annotations

import pytest

from app.integrations.fmcsa.client import (
    FMCSANetworkError,
    FMCSARateLimitError,
    MockFMCSAClient,
    OfficialFMCSAClient,
)


@pytest.fixture
def fmcsa_client():
    return MockFMCSAClient()


class TestFMCSAAdapter:
    @pytest.mark.asyncio
    async def test_active_broker_lookup_success(self, fmcsa_client):
        """Looking up legitimate MC returns verified authorized record with full provenance."""
        record = await fmcsa_client.get_by_mc("248762")
        assert record is not None
        assert record.legal_name == "C.H. ROBINSON COMPANY INC"
        assert record.operating_status == "AUTHORIZED"
        assert record.operating_type == "BROKER"
        assert record.bond_status == "ACTIVE"
        assert record.bond_amount == 75000.0
        assert record.is_authorized_broker is True
        assert record.source == "fmcsa_qcmobile_fixture"
        assert record.endpoint == "/carriers/mc/248762"
        assert record.retrieved_at is not None

    @pytest.mark.asyncio
    async def test_non_existent_broker_returns_none(self, fmcsa_client):
        """Looking up unknown MC returns None (never synthetic green defaults)."""
        record = await fmcsa_client.get_by_mc("000000")
        assert record is None

    @pytest.mark.asyncio
    async def test_revoked_broker_detected(self, fmcsa_client):
        """Revoked operating authority and inactive bond are detected."""
        record = await fmcsa_client.get_by_mc("999888")
        assert record is not None
        assert record.operating_status == "REVOKED"
        assert record.allowed_to_operate is False
        assert record.bond_status == "INACTIVE"
        assert record.is_authorized_broker is False

    @pytest.mark.asyncio
    async def test_insufficient_bond_violates_map21(self, fmcsa_client):
        """Brokers with bond below $75,000 regulatory minimum are not authorized."""
        record = await fmcsa_client.get_by_mc("111222")
        assert record is not None
        assert record.bond_amount == 50000.0  # Below $75k
        assert record.is_authorized_broker is False

    @pytest.mark.asyncio
    async def test_network_failure_raises_network_error(self, fmcsa_client):
        """Upstream timeout or connection error raises FMCSANetworkError."""
        with pytest.raises(FMCSANetworkError, match="timed out"):
            await fmcsa_client.get_by_mc("TIMEOUT")

    @pytest.mark.asyncio
    async def test_rate_limit_raises_rate_limit_error(self, fmcsa_client):
        """Rate limit HTTP 429 raises FMCSARateLimitError."""
        with pytest.raises(FMCSARateLimitError, match="rate limit"):
            await fmcsa_client.get_by_mc("RATELIMIT")

    def test_production_fail_closed_without_key(self, monkeypatch):
        """In production environment, OfficialFMCSAClient refuses startup without API key."""
        monkeypatch.setenv("ENVIRONMENT", "production")
        from app.core.config import get_settings
        get_settings.cache_clear()

        with pytest.raises(ValueError, match="FMCSA_API_KEY must be configured"):
            OfficialFMCSAClient(api_key="")
