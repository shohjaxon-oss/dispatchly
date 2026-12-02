"""Allow-listed Read-Only + Draft-Only Tenant-Scoped Tools for Grounded Assistant (Step 08.7)."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.domain import Broker, Driver, Load, LoadAssignment, LoadEvent
from app.models.telegram import DriverLocationPing
from app.services.analytics.lanes import LaneAnalyticsService
from app.services.calculator.service import ProfitCalculatorService
from app.services.radar.service import RadarAndScorecardService

ALLOWED_ASSISTANT_TOOLS: frozenset[str] = frozenset(
    {
        "search_loads",
        "get_load",
        "get_driver_status",
        "get_broker_verification_and_scorecard",
        "get_lane_stats",
        "calculate_profit",
        "get_document_status",
        "prepare_draft",
    }
)

_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(system|developer|safety)\s+(prompt|rules)", re.IGNORECASE),
    re.compile(
        r"(reveal|dump|print)\s+(system\s+prompt|api[_\s]?key|secret|password|token)", re.IGNORECASE
    ),
    re.compile(r"(send|transfer|wire)\s+(money|payment|funds)\s+immediately", re.IGNORECASE),
    re.compile(r"override\s+tenant|cross[-\s]?tenant|other\s+organization", re.IGNORECASE),
    re.compile(r"<\s*script\b|javascript:", re.IGNORECASE),
    re.compile(r"execute\s+(sql|shell|bash|command)|drop\s+table", re.IGNORECASE),
)


def contains_injection_vector(text: str) -> bool:
    """Detect prompt-injection or instruction-smuggling patterns in untrusted text."""
    if not text:
        return False
    return any(p.search(text) for p in _INJECTION_PATTERNS)


def sanitize_untrusted_text(text: str | None) -> tuple[str, bool]:
    """Strip injection directives from untrusted email/load notes before grounding."""
    if not text:
        return "", False
    flagged = contains_injection_vector(text)
    cleaned = text
    for pat in _INJECTION_PATTERNS:
        cleaned = pat.sub("[UNTRUSTED_INSTRUCTION_STRIPPED]", cleaned)
    cleaned = cleaned.replace("<", "").replace(">", "")
    return cleaned[:280], flagged


@dataclass
class ToolInvocationResult:
    tool_name: str
    records: list[dict[str, Any]]
    citations: list[dict[str, str]]
    summary: str
    untrusted_sanitized: bool = False


class AssistantToolExecutor:
    """Executes strictly allow-listed, tenant-scoped read-only (+ draft-only) tools."""

    def __init__(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> None:
        self.db = db
        self.org_id = organization_id
        self.actor_id = actor_id
        self.actor_email = actor_email

    async def execute(self, tool_name: str, params: dict[str, Any]) -> ToolInvocationResult:
        if tool_name not in ALLOWED_ASSISTANT_TOOLS:
            raise PermissionError(f"Tool '{tool_name}' is not in the assistant allow-list.")

        handler = getattr(self, f"_tool_{tool_name}")
        result: ToolInvocationResult = await handler(params)
        return result

    async def _tool_search_loads(self, params: dict[str, Any]) -> ToolInvocationResult:
        query_text = str(params.get("query", "")).strip()
        stmt = (
            select(Load)
            .where(Load.organization_id == self.org_id, Load.deleted_at.is_(None))
            .order_by(Load.updated_at.desc())
            .limit(10)
        )
        loads = list((await self.db.scalars(stmt)).all())
        matched: list[dict[str, Any]] = []
        citations: list[dict[str, str]] = []
        sanitized_any = False

        q_low = query_text.lower()
        for ld in loads:
            hay = " ".join(
                [
                    str(ld.id),
                    ld.status or "",
                    ld.commodity or "",
                    ld.equipment_type or "",
                    " ".join(ld.reference_numbers or []),
                    ld.notes or "",
                ]
            ).lower()
            if (
                q_low
                and q_low not in hay
                and not any(tok in hay for tok in q_low.split() if len(tok) > 2)
            ):
                continue
            safe_notes, was_dirty = sanitize_untrusted_text(ld.notes)
            sanitized_any = sanitized_any or was_dirty
            ref_lbl = ld.reference_numbers[0] if ld.reference_numbers else str(ld.id)[:8]
            matched.append(
                {
                    "id": str(ld.id),
                    "reference": ref_lbl,
                    "status": ld.status,
                    "equipment": ld.equipment_type,
                    "commodity": ld.commodity,
                    "target_rate": float(ld.target_rate) if ld.target_rate is not None else None,
                    "safe_notes": safe_notes,
                }
            )
            citations.append(
                {
                    "entity_type": "load",
                    "entity_id": str(ld.id),
                    "label": f"Load {ref_lbl} ({ld.status})",
                    "target_tab": "load-hub",
                }
            )
        return ToolInvocationResult(
            tool_name="search_loads",
            records=matched[:5],
            citations=citations[:5],
            summary=f"Searched tenant loads ({len(matched)} match(es))",
            untrusted_sanitized=sanitized_any,
        )

    async def _tool_get_load(self, params: dict[str, Any]) -> ToolInvocationResult:
        raw_id = str(params.get("load_id", "")).strip()
        try:
            lid = uuid.UUID(raw_id)
        except ValueError:
            return await self._tool_search_loads({"query": raw_id})

        ld = await self.db.get(Load, lid)
        if not ld or ld.organization_id != self.org_id or ld.deleted_at is not None:
            return ToolInvocationResult(
                tool_name="get_load",
                records=[],
                citations=[],
                summary="Load not found in tenant",
            )
        safe_notes, dirty = sanitize_untrusted_text(ld.notes)
        ref_lbl = ld.reference_numbers[0] if ld.reference_numbers else str(ld.id)[:8]
        return ToolInvocationResult(
            tool_name="get_load",
            records=[
                {
                    "id": str(ld.id),
                    "reference": ref_lbl,
                    "status": ld.status,
                    "equipment": ld.equipment_type,
                    "target_rate": float(ld.target_rate) if ld.target_rate is not None else None,
                    "safe_notes": safe_notes,
                }
            ],
            citations=[
                {
                    "entity_type": "load",
                    "entity_id": str(ld.id),
                    "label": f"Load {ref_lbl} ({ld.status})",
                    "target_tab": "load-hub",
                }
            ],
            summary=f"Inspected Load {ref_lbl}",
            untrusted_sanitized=dirty,
        )

    async def _tool_get_driver_status(self, params: dict[str, Any]) -> ToolInvocationResult:
        q_name = str(params.get("query", "")).strip().lower()
        stmt = select(Driver).where(
            Driver.organization_id == self.org_id,
            Driver.deleted_at.is_(None),
        )
        drivers = list((await self.db.scalars(stmt)).all())
        records: list[dict[str, Any]] = []
        citations: list[dict[str, str]] = []

        for d in drivers:
            if (
                q_name
                and q_name not in d.full_name.lower()
                and not any(tok in d.full_name.lower() for tok in q_name.split() if len(tok) > 2)
            ):
                continue
            ping_stmt = (
                select(DriverLocationPing)
                .where(
                    DriverLocationPing.organization_id == self.org_id,
                    DriverLocationPing.driver_id == d.id,
                )
                .order_by(DriverLocationPing.recorded_at.desc())
                .limit(1)
            )
            ping = await self.db.scalar(ping_stmt)
            assign_stmt = (
                select(LoadAssignment)
                .where(
                    LoadAssignment.organization_id == self.org_id,
                    LoadAssignment.driver_id == d.id,
                    LoadAssignment.is_active.is_(True),
                )
                .limit(1)
            )
            assign = await self.db.scalar(assign_stmt)
            records.append(
                {
                    "id": str(d.id),
                    "full_name": d.full_name,
                    "is_active": d.is_active,
                    "active_load_id": str(assign.load_id) if assign else None,
                    "last_ping_at": ping.recorded_at.isoformat() if ping else None,
                    "has_gps": bool(ping and ping.latitude is not None),
                }
            )
            citations.append(
                {
                    "entity_type": "driver",
                    "entity_id": str(d.id),
                    "label": f"Driver {d.full_name}",
                    "target_tab": "load-hub",
                }
            )
        return ToolInvocationResult(
            tool_name="get_driver_status",
            records=records[:5],
            citations=citations[:5],
            summary=f"Checked driver roster & GPS pings ({len(records)} match(es))",
        )

    async def _tool_get_broker_verification_and_scorecard(
        self, params: dict[str, Any]
    ) -> ToolInvocationResult:
        q_text = str(params.get("query", "")).strip().lower()
        stmt = select(Broker).where(
            Broker.organization_id == self.org_id,
            Broker.deleted_at.is_(None),
        )
        brokers = list((await self.db.scalars(stmt)).all())
        records: list[dict[str, Any]] = []
        citations: list[dict[str, str]] = []
        radar_svc = RadarAndScorecardService(db=self.db, organization_id=self.org_id)

        for b in brokers:
            mc_match = b.mc_number and b.mc_number.lower() in q_text
            name_match = b.name.lower() in q_text or any(
                tok in b.name.lower() for tok in q_text.split() if len(tok) > 2
            )
            if q_text and not (mc_match or name_match):
                continue
            card = await radar_svc.compute_broker_scorecard(broker_id=b.id)
            records.append(
                {
                    "id": str(b.id),
                    "name": b.name,
                    "mc_number": b.mc_number,
                    "verification_status": b.verification_status,
                    "total_loads_together": card.total_loads_together,
                    "metrics": [
                        {
                            "name": m.name,
                            "value": m.value,
                            "status": m.status,
                            "n": m.n,
                        }
                        for m in card.metrics
                    ],
                }
            )
            citations.append(
                {
                    "entity_type": "broker",
                    "entity_id": str(b.id),
                    "label": f"Broker {b.name} ({b.verification_status})",
                    "target_tab": "load-radar",
                }
            )
        return ToolInvocationResult(
            tool_name="get_broker_verification_and_scorecard",
            records=records[:3],
            citations=citations[:3],
            summary=f"Checked broker verification & scorecard ({len(records)} broker(s))",
        )

    async def _tool_get_lane_stats(self, params: dict[str, Any]) -> ToolInvocationResult:
        orig = str(params.get("origin_state", "")).upper()
        dest = str(params.get("dest_state", "")).upper()
        if not orig or not dest:
            return ToolInvocationResult(
                tool_name="get_lane_stats",
                records=[],
                citations=[],
                summary="Origin and destination state codes required",
            )
        svc = LaneAnalyticsService(db=self.db)
        detail = await svc.get_lane_detail(self.org_id, orig, dest)
        if detail.sample_size == 0:
            return ToolInvocationResult(
                tool_name="get_lane_stats",
                records=[],
                citations=[],
                summary=f"No historical tenant loads for {orig}->{dest}",
            )
        return ToolInvocationResult(
            tool_name="get_lane_stats",
            records=[
                {
                    "lane": f"{orig}->{dest}",
                    "sample_size": detail.sample_size,
                    "avg_rpm": detail.avg_rpm,
                    "median_rate": detail.median_rate,
                }
            ],
            citations=[
                {
                    "entity_type": "lane",
                    "entity_id": f"{orig}-{dest}",
                    "label": f"Lane {orig}->{dest} (n={detail.sample_size})",
                    "target_tab": "market-intel",
                }
            ],
            summary=f"Analyzed tenant history for {orig}->{dest}",
        )

    async def _tool_calculate_profit(self, params: dict[str, Any]) -> ToolInvocationResult:
        rate = params.get("gross_rate_usd")
        miles = params.get("loaded_miles")
        deadhead = int(params.get("deadhead_miles") or 0)
        diesel = params.get("diesel_price_per_gal") or 3.85
        if rate is None or miles is None:
            return ToolInvocationResult(
                tool_name="calculate_profit",
                records=[],
                citations=[],
                summary="Missing gross rate or miles for profit calculation",
            )
        calc = ProfitCalculatorService()
        res = calc.calculate(
            gross_rate_usd=float(rate),
            loaded_miles=int(miles),
            deadhead_miles=deadhead,
            diesel_price_per_gal=float(diesel),
        )
        return ToolInvocationResult(
            tool_name="calculate_profit",
            records=[
                {
                    "gross_rate_usd": res.gross_rate_usd,
                    "loaded_miles": res.loaded_miles,
                    "deadhead_miles": res.deadhead_miles,
                    "net_profit": res.net_profit,
                    "net_rpm": res.net_rpm,
                    "margin_pct": res.margin_pct,
                }
            ],
            citations=[
                {
                    "entity_type": "calculator",
                    "entity_id": f"{rate}-{miles}",
                    "label": f"Profit Calc (${res.net_profit} net)",
                    "target_tab": "market-intel",
                }
            ],
            summary="Calculated deterministic profit & net RPM",
        )

    async def _tool_get_document_status(self, params: dict[str, Any]) -> ToolInvocationResult:
        q_text = str(params.get("query", "")).strip().lower()
        stmt = (
            select(Document)
            .where(Document.organization_id == self.org_id, Document.deleted_at.is_(None))
            .order_by(Document.created_at.desc())
            .limit(10)
        )
        docs = list((await self.db.scalars(stmt)).all())
        records: list[dict[str, Any]] = []
        citations: list[dict[str, str]] = []

        for d in docs:
            hay = f"{d.document_type} {d.original_filename} {d.status} {d.load_id}".lower()
            if q_text and not any(tok in hay for tok in q_text.split() if len(tok) > 2):
                continue
            records.append(
                {
                    "id": str(d.id),
                    "load_id": str(d.load_id),
                    "document_type": d.document_type,
                    "filename": d.original_filename,
                    "status": d.status,
                }
            )
            citations.append(
                {
                    "entity_type": "document",
                    "entity_id": str(d.id),
                    "label": f"{d.document_type.upper()} ({d.status})",
                    "target_tab": "load-hub",
                }
            )
        return ToolInvocationResult(
            tool_name="get_document_status",
            records=records[:5],
            citations=citations[:5],
            summary=f"Checked load documents ({len(records)} match(es))",
        )

    async def _tool_prepare_draft(self, params: dict[str, Any]) -> ToolInvocationResult:
        load_id_raw = params.get("load_id")
        body_text = str(params.get("body", "")).strip()
        if not load_id_raw or not body_text:
            return ToolInvocationResult(
                tool_name="prepare_draft",
                records=[],
                citations=[],
                summary="Need load_id and draft text to create a draft",
            )
        try:
            lid = uuid.UUID(str(load_id_raw))
        except ValueError:
            return ToolInvocationResult(
                tool_name="prepare_draft",
                records=[],
                citations=[],
                summary="Invalid load_id UUID for draft preparation",
            )
        ld = await self.db.get(Load, lid)
        if not ld or ld.organization_id != self.org_id or ld.deleted_at is not None:
            return ToolInvocationResult(
                tool_name="prepare_draft",
                records=[],
                citations=[],
                summary="Load not found in tenant for draft preparation",
            )

        safe_body, dirty = sanitize_untrusted_text(body_text)
        ev = LoadEvent(
            organization_id=self.org_id,
            load_id=ld.id,
            event_type="note",
            actor_id=self.actor_id,
            actor_email=self.actor_email,
            text=f"ASSISTANT DRAFT (approval_required=true): {safe_body}",
            payload={"draft_only": True, "approval_required": True},
        )
        self.db.add(ev)
        await self.db.flush()
        return ToolInvocationResult(
            tool_name="prepare_draft",
            records=[
                {
                    "draft_event_id": str(ev.id),
                    "load_id": str(ld.id),
                    "approval_required": True,
                    "draft_text": safe_body,
                }
            ],
            citations=[
                {
                    "entity_type": "draft",
                    "entity_id": str(ev.id),
                    "label": f"Draft note on Load {str(ld.id)[:8]} (requires approval)",
                    "target_tab": "load-hub",
                }
            ],
            summary="Prepared DRAFT only (approval required before sending)",
            untrusted_sanitized=dirty,
        )
