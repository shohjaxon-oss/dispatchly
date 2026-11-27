"""Tenant-scoped Global Search Service (Step 08.2)."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.domain import Broker, CarrierClient, Driver, Load
from app.models.ingestion import Message
from app.schemas.search import SearchGroupedResponse, SearchResultItem

logger = logging.getLogger(__name__)


class SearchService:
  def __init__(
      self,
      db: AsyncSession,
      organization_id: uuid.UUID,
      user_role: str = "dispatcher",
  ) -> None:
    self.db = db
    self.organization_id = organization_id
    self.user_role = user_role

  async def search(
      self,
      query: str,
      *,
      entity_types: list[str] | None = None,
      limit_per_group: int = 10,
  ) -> SearchGroupedResponse:
    """Execute cross-entity search with strict tenant scoping and permission enforcement."""
    cleaned = query.strip()
    if not cleaned or len(cleaned) < 2:
      return SearchGroupedResponse(
          query=cleaned,
          total_matches=0,
          groups={
              "loads": [],
              "brokers": [],
              "carriers": [],
              "drivers": [],
              "messages": [],
              "documents": [],
          },
      )

    pattern = f"%{cleaned}%"
    selected_types = set(
        entity_types
        or ["loads", "brokers", "carriers", "drivers", "messages", "documents"]
    )
    groups: dict[str, list[SearchResultItem]] = {
        "loads": [],
        "brokers": [],
        "carriers": [],
        "drivers": [],
        "messages": [],
        "documents": [],
    }
    total_matches = 0

    # 1. Loads search
    if "loads" in selected_types:
      stmt = (
          select(Load)
          .where(
              Load.organization_id == self.organization_id,
              Load.deleted_at.is_(None),
              or_(
                  Load.status.ilike(pattern),
                  Load.commodity.ilike(pattern),
                  Load.notes.ilike(pattern),
              ),
          )
          .limit(limit_per_group)
      )
      loads = (await self.db.scalars(stmt)).all()
      for l in loads:
        short_id = str(l.id)[:8]
        label = l.commodity or l.equipment_type or "Freight"
        groups["loads"].append(
            SearchResultItem(
                id=str(l.id),
                entity_type="load",
                title=f"Load #{short_id} ({label})",
                subtitle=f"Status: {l.status.upper()} • {l.equipment_type}",
                highlights=[f"Match on {l.status}"],
                metadata={
                    "status": l.status,
                    "target_rate": (
                        float(l.target_rate)
                        if l.target_rate and self.user_role != "viewer"
                        else None
                    ),
                },
                target_tab="load-hub",
            )
        )

    # 2. Brokers search
    if "brokers" in selected_types:
      stmt = (
          select(Broker)
          .where(
              Broker.organization_id == self.organization_id,
              Broker.deleted_at.is_(None),
              or_(
                  Broker.name.ilike(pattern),
                  Broker.mc_number.ilike(pattern),
                  Broker.dot_number.ilike(pattern),
              ),
          )
          .limit(limit_per_group)
      )
      brokers = (await self.db.scalars(stmt)).all()
      for b in brokers:
        groups["brokers"].append(
            SearchResultItem(
                id=str(b.id),
                entity_type="broker",
                title=b.name,
                subtitle=f"MC: {b.mc_number or 'N/A'} • Status: {b.verification_status}",
                highlights=[f"Match on {b.name}"],
                metadata={
                    "mc_number": b.mc_number,
                    "status": b.verification_status,
                },
                target_tab="load-hub",
            )
        )

    # 3. Carrier clients search
    if "carriers" in selected_types:
      stmt = (
          select(CarrierClient)
          .where(
              CarrierClient.organization_id == self.organization_id,
              CarrierClient.deleted_at.is_(None),
              or_(
                  CarrierClient.legal_name.ilike(pattern),
                  CarrierClient.mc_number.ilike(pattern),
                  CarrierClient.dot_number.ilike(pattern),
              ),
          )
          .limit(limit_per_group)
      )
      carriers = (await self.db.scalars(stmt)).all()
      for c in carriers:
        groups["carriers"].append(
            SearchResultItem(
                id=str(c.id),
                entity_type="carrier",
                title=c.legal_name,
                subtitle=(
                    f"MC: {c.mc_number or 'N/A'} • DOT: {c.dot_number or 'N/A'}"
                ),
                highlights=[f"Match on {c.legal_name}"],
                metadata={
                    "mc_number": c.mc_number,
                    "dot_number": c.dot_number,
                },
                target_tab="settings",
            )
        )

    # 4. Drivers search
    if "drivers" in selected_types:
      stmt = (
          select(Driver)
          .where(
              Driver.organization_id == self.organization_id,
              Driver.deleted_at.is_(None),
              or_(
                  Driver.full_name.ilike(pattern),
                  Driver.phone.ilike(pattern),
              ),
          )
          .limit(limit_per_group)
      )
      drivers = (await self.db.scalars(stmt)).all()
      for d in drivers:
        masked_phone = (
            f"***-{d.phone[-4:]}" if d.phone and len(d.phone) >= 4 else "N/A"
        )
        groups["drivers"].append(
            SearchResultItem(
                id=str(d.id),
                entity_type="driver",
                title=d.full_name,
                subtitle=(
                    f"Phone: {masked_phone} • Lang: {d.language.upper()}"
                ),
                highlights=[f"Match on {d.full_name}"],
                metadata={
                    "language": d.language,
                    "is_active": d.is_active,
                },
                target_tab="load-hub",
            )
        )

    # 5. Inbound Messages search
    if "messages" in selected_types:
      stmt = (
          select(Message)
          .where(
              Message.organization_id == self.organization_id,
              Message.deleted_at.is_(None),
              or_(
                  Message.subject.ilike(pattern),
                  Message.sender_email.ilike(pattern),
                  Message.raw_text.ilike(pattern),
              ),
          )
          .limit(limit_per_group)
      )
      messages = (await self.db.scalars(stmt)).all()
      for m in messages:
        groups["messages"].append(
            SearchResultItem(
                id=str(m.id),
                entity_type="message",
                title=m.subject or "Untitled Freight Intake",
                subtitle=f"From: {m.sender_email or 'Direct Upload'}",
                highlights=[f"Match in message {m.subject or ''}"],
                metadata={
                    "status": m.status,
                    "received_at": (
                        m.received_at.isoformat() if m.received_at else None
                    ),
                },
                target_tab="inbox",
            )
        )

    # 6. Documents search
    if "documents" in selected_types and self.user_role != "viewer":
      stmt = (
          select(Document)
          .where(
              Document.organization_id == self.organization_id,
              Document.deleted_at.is_(None),
              or_(
                  Document.original_filename.ilike(pattern),
                  Document.document_type.ilike(pattern),
                  Document.extracted_text.ilike(pattern),
              ),
          )
          .limit(limit_per_group)
      )
      docs = (await self.db.scalars(stmt)).all()
      for doc in docs:
        groups["documents"].append(
            SearchResultItem(
                id=str(doc.id),
                entity_type="document",
                title=doc.original_filename,
                subtitle=(
                    f"Type: {doc.document_type.upper()} • Status: {doc.status}"
                ),
                highlights=[f"Match on {doc.original_filename}"],
                metadata={
                    "document_type": doc.document_type,
                    "load_id": str(doc.load_id) if doc.load_id else None,
                },
                target_tab="load-hub",
            )
        )

    total_matches = sum(len(items) for items in groups.values())
    return SearchGroupedResponse(
        query=cleaned,
        total_matches=total_matches,
        groups=groups,
    )
