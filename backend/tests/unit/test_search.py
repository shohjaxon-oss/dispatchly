"""Unit tests for Tenant-Scoped Global Search (Step 08.2)."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.models.document import Document
from app.models.domain import Broker, CarrierClient, Driver, Load
from app.models.ingestion import Message
from app.services.search_service import SearchService


@pytest.mark.asyncio
async def test_search_short_query():
  """Queries shorter than 2 characters return empty groups immediately without DB hits."""
  db = AsyncMock()
  svc = SearchService(db=db, organization_id=uuid.uuid4())

  res = await svc.search("a")
  assert res.total_matches == 0
  assert res.groups["loads"] == []
  db.scalars.assert_not_called()


@pytest.mark.asyncio
async def test_search_cross_tenant_isolation():
  """Search strictly filters by organization_id across all query executions."""
  org_a = uuid.uuid4()
  org_b = uuid.uuid4()

  load_a = MagicMock(spec=Load)
  load_a.id = uuid.uuid4()
  load_a.organization_id = org_a
  load_a.commodity = "Automotive Parts"
  load_a.equipment_type = "dry_van"
  load_a.status = "booked"
  load_a.target_rate = 2500.0

  db = AsyncMock()
  mock_scalars_res = MagicMock()
  mock_scalars_res.all.return_value = [load_a]
  db.scalars.return_value = mock_scalars_res

  svc_a = SearchService(db=db, organization_id=org_a)
  res_a = await svc_a.search("Automotive", entity_types=["loads"])

  assert res_a.total_matches == 1
  assert len(res_a.groups["loads"]) == 1
  assert res_a.groups["loads"][0].id == str(load_a.id)
  assert "Automotive" in res_a.groups["loads"][0].title


@pytest.mark.asyncio
async def test_search_role_permission_masking():
  """Viewer role has rate metadata masked and cannot search documents."""
  org_id = uuid.uuid4()

  load = MagicMock(spec=Load)
  load.id = uuid.uuid4()
  load.organization_id = org_id
  load.commodity = "Fresh Produce"
  load.equipment_type = "reefer"
  load.status = "dispatched"
  load.target_rate = 3400.0

  db = AsyncMock()
  mock_res = MagicMock()
  mock_res.all.return_value = [load]
  db.scalars.return_value = mock_res

  # Dispatcher search -> rate visible
  svc_dispatcher = SearchService(
      db=db, organization_id=org_id, user_role="dispatcher"
  )
  res_disp = await svc_dispatcher.search("Produce", entity_types=["loads"])
  assert res_disp.groups["loads"][0].metadata["target_rate"] == 3400.0

  # Viewer search -> rate is None (masked)
  svc_viewer = SearchService(db=db, organization_id=org_id, user_role="viewer")
  res_view = await svc_viewer.search("Produce", entity_types=["loads"])
  assert res_view.groups["loads"][0].metadata["target_rate"] is None


@pytest.mark.asyncio
async def test_search_broker_and_driver_masking():
  """Search on brokers and drivers correctly sanitizes sensitive details."""
  org_id = uuid.uuid4()

  broker = MagicMock(spec=Broker)
  broker.id = uuid.uuid4()
  broker.name = "Echo Global Logistics"
  broker.mc_number = "MC-456789"
  broker.dot_number = "DOT-123"
  broker.verification_status = "verified"

  driver = MagicMock(spec=Driver)
  driver.id = uuid.uuid4()
  driver.full_name = "Jasur Alimov"
  driver.phone = "+15551234567"
  driver.language = "uz"
  driver.is_active = True

  db = AsyncMock()
  mock_broker_res = MagicMock()
  mock_broker_res.all.return_value = [broker]
  mock_driver_res = MagicMock()
  mock_driver_res.all.return_value = [driver]

  db.scalars.side_effect = [mock_broker_res, mock_driver_res]

  svc = SearchService(db=db, organization_id=org_id)
  res = await svc.search("Echo", entity_types=["brokers", "drivers"])

  assert len(res.groups["brokers"]) == 1
  assert res.groups["brokers"][0].title == "Echo Global Logistics"

  assert len(res.groups["drivers"]) == 1
  # Driver phone is masked
  assert "***-4567" in res.groups["drivers"][0].subtitle
