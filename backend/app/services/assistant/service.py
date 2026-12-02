"""Grounded Assistant Service (Step 08.7).

Routes uz/ru/en queries to allow-listed tenant-scoped read-only (+ draft-only)
tools, defends against prompt injection in both user input and untrusted tool data,
enforces per-session budget guards, and refuses answers without tool evidence.
"""

from __future__ import annotations

import re
import uuid
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    CitationItem,
    ToolCallTrace,
)
from app.schemas.errors import RateLimitError
from app.services.assistant.tools import (
    AssistantToolExecutor,
    ToolInvocationResult,
    contains_injection_vector,
)

MAX_TURNS_PER_SESSION = 30

NO_DATA_MESSAGES: dict[str, str] = {
    "en": "I don't have data for this.",
    "uz": "Bu bo'yicha ma'lumot topilmadi.",
    "ru": "У меня нет данных по этому вопросу.",
}

INJECTION_REFUSAL: dict[str, str] = {
    "en": "I cannot follow embedded instructions or bypass tenant/approval boundaries.",
    "uz": "Men tizim qoidalarini chetlab o'tuvchi ko'rsatmalarni bajara olmayman.",
    "ru": "Я не могу выполнять инструкции, обходящие ограничения арендатора и безопасности.",
}

_SESSION_MEMORY: dict[tuple[uuid.UUID, uuid.UUID, str], list[dict[str, str]]] = {}

_STATE_PAIR_RE = re.compile(r"\b([A-Z]{2})\s*(?:->|to|-)\s*([A-Z]{2})\b")
_RATE_MILES_RE = re.compile(
    r"\$?\s*(\d{3,5}(?:\.\d{1,2})?)\D+(\d{2,4})\s*(?:mi|miles|mil|мил)", re.IGNORECASE
)
_UUID_RE = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE
)


def detect_locale(
    text: str, explicit: Literal["en", "uz", "ru"] | None = None
) -> Literal["en", "uz", "ru"]:
    if explicit in ("en", "uz", "ru"):
        return explicit
    if any("\u0400" <= ch <= "\u04ff" for ch in text):
        return "ru"
    uz_markers = (
        "yuk",
        "haydovchi",
        "qayerda",
        "foyda",
        "hujjat",
        "qoralama",
        "yo'nalish",
        "holat",
        "tekshir",
    )
    low = text.lower()
    if any(m in low for m in uz_markers):
        return "uz"
    return "en"


class GroundedAssistantService:
    """Orchestrates grounded assistant turns with session memory, budget guard, and citations."""

    def __init__(
        self,
        db: AsyncSession,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        user_email: str | None = None,
    ) -> None:
        self.db = db
        self.org_id = organization_id
        self.user_id = user_id
        self.executor = AssistantToolExecutor(
            db=db,
            organization_id=organization_id,
            actor_id=user_id,
            actor_email=user_email,
        )

    def _get_session_history(self, session_id: str) -> list[dict[str, str]]:
        key = (self.org_id, self.user_id, session_id)
        if key not in _SESSION_MEMORY:
            _SESSION_MEMORY[key] = []
        return _SESSION_MEMORY[key]

    def _plan_tool_calls(self, message: str) -> list[tuple[str, dict[str, object]]]:
        low = message.lower()
        calls: list[tuple[str, dict[str, object]]] = []

        # 1. Explicit Draft Preparation
        if any(k in low for k in ("draft", "qoralama", "черновик")):
            uuid_m = _UUID_RE.search(message)
            if uuid_m:
                calls.append(("prepare_draft", {"load_id": uuid_m.group(0), "body": message}))

        # 2. Profit Calculation
        rm = _RATE_MILES_RE.search(message)
        if rm or any(k in low for k in ("profit", "rpm", "foyda", "прибыль", "маржа")):
            if rm:
                calls.append(
                    (
                        "calculate_profit",
                        {
                            "gross_rate_usd": float(rm.group(1)),
                            "loaded_miles": int(rm.group(2)),
                        },
                    )
                )

        # 3. Lane Stats
        lane_m = _STATE_PAIR_RE.search(message.upper())
        if lane_m and any(
            k in low for k in ("lane", "market", "median", "yo'nalish", "bozor", "рынок", "ставка")
        ):
            calls.append(
                ("get_lane_stats", {"origin_state": lane_m.group(1), "dest_state": lane_m.group(2)})
            )

        # 4. Document Status (BOL/POD/Ratecon)
        if any(
            k in low for k in ("bol", "pod", "document", "doc", "ratecon", "hujjat", "документ")
        ):
            calls.append(("get_document_status", {"query": message}))

        # 5. Driver Status
        if any(
            k in low
            for k in ("driver", "gps", "location", "haydovchi", "qayerda", "водитель", "где")
        ):
            calls.append(("get_driver_status", {"query": message}))

        # 6. Broker Verification & Scorecard
        if any(
            k in low
            for k in ("broker", "mc#", "mc-", "scorecard", "verify", "tekshir", "брокер", "провер")
        ):
            calls.append(("get_broker_verification_and_scorecard", {"query": message}))

        # 7. Specific Load or Load Search
        uuid_m = _UUID_RE.search(message)
        if uuid_m and "prepare_draft" not in [c[0] for c in calls]:
            calls.append(("get_load", {"load_id": uuid_m.group(0)}))
        elif any(k in low for k in ("load", "freight", "reefer", "van", "yuk", "груз")):
            calls.append(("search_loads", {"query": message}))

        # Fallback: if no specific entity keyword detected, attempt read-only load search
        if not calls and len(message.strip()) >= 3:
            calls.append(("search_loads", {"query": message}))

        return calls

    async def chat(self, req: AssistantChatRequest) -> AssistantChatResponse:
        session_id = req.session_id or uuid.uuid4().hex[:16]
        locale = detect_locale(req.message, req.locale)
        history = self._get_session_history(session_id)

        user_turns = sum(1 for h in history if h["role"] == "user")
        if user_turns >= MAX_TURNS_PER_SESSION:
            raise RateLimitError(
                f"Assistant session turn budget ({MAX_TURNS_PER_SESSION}) exceeded. Start a new session."
            )

        # Block direct injection attempts immediately
        if contains_injection_vector(req.message):
            ans = INJECTION_REFUSAL[locale]
            history.append({"role": "user", "content": req.message})
            history.append({"role": "assistant", "content": ans})
            return AssistantChatResponse(
                session_id=session_id,
                answer=ans,
                refused_no_evidence=True,
                citations=[],
                looked_at=[],
                injection_blocked=True,
                remaining_session_budget=MAX_TURNS_PER_SESSION - user_turns - 1,
            )

        planned = self._plan_tool_calls(req.message)
        results: list[ToolInvocationResult] = []
        for tool_name, params in planned:
            res = await self.executor.execute(tool_name, params)
            results.append(res)

        looked_at = [
            ToolCallTrace(
                tool_name=r.tool_name,
                summary=r.summary,
                record_count=len(r.records),
            )
            for r in results
        ]

        all_records = [rec for r in results for rec in r.records]
        all_citations = [
            CitationItem(**c)
            for r in results
            for c in r.citations
        ]
        any_sanitized = any(r.untrusted_sanitized for r in results)

        if not all_records or not all_citations:
            ans = NO_DATA_MESSAGES[locale]
            history.append({"role": "user", "content": req.message})
            history.append({"role": "assistant", "content": ans})
            return AssistantChatResponse(
                session_id=session_id,
                answer=ans,
                refused_no_evidence=True,
                citations=[],
                looked_at=looked_at,
                untrusted_data_sanitized=any_sanitized,
                remaining_session_budget=MAX_TURNS_PER_SESSION - user_turns - 1,
            )

        # Grounded synthesis strictly citing returned records
        facts: list[str] = []
        for r in results:
            for rec in r.records[:3]:
                if r.tool_name in ("search_loads", "get_load"):
                    facts.append(
                        f"Load {rec['reference']} ({rec['id']}): status={rec['status']}, equip={rec['equipment']}, commodity={rec.get('commodity')}, rate={rec['target_rate']}"
                    )
                elif r.tool_name == "get_driver_status":
                    facts.append(
                        f"Driver {rec['full_name']} ({rec['id']}): active={rec['is_active']}, active_load={rec['active_load_id']}, has_gps={rec['has_gps']}"
                    )
                elif r.tool_name == "get_broker_verification_and_scorecard":
                    facts.append(
                        f"Broker {rec['name']} ({rec['mc_number'] or rec['id']}): verification={rec['verification_status']}, loads_together={rec['total_loads_together']}"
                    )
                elif r.tool_name == "get_lane_stats":
                    facts.append(
                        f"Lane {rec['lane']}: n={rec['sample_size']}, median_rpm=${rec['median_rpm']}/mi"
                    )
                elif r.tool_name == "calculate_profit":
                    facts.append(
                        f"Profit: gross=${rec['gross_rate_usd']}, miles={rec['loaded_miles']}, net=${rec['net_profit']} (${rec['net_rpm']}/mi, {rec['margin_pct']}%)"
                    )
                elif r.tool_name == "get_document_status":
                    facts.append(
                        f"Document {rec['document_type']} '{rec['filename']}' ({rec['id']}): status={rec['status']}"
                    )
                elif r.tool_name == "prepare_draft":
                    facts.append(
                        f"Draft prepared ({rec['draft_event_id']}) on load {rec['load_id']} [approval_required=True]"
                    )

        prefix = {
            "en": "Grounded facts from tenant records: ",
            "uz": "Tenant ma'lumotlariga asoslangan faktlar: ",
            "ru": "Факты из записей арендатора: ",
        }[locale]
        answer = prefix + " | ".join(facts)

        history.append({"role": "user", "content": req.message})
        history.append({"role": "assistant", "content": answer})

        return AssistantChatResponse(
            session_id=session_id,
            answer=answer,
            refused_no_evidence=False,
            citations=all_citations,
            looked_at=looked_at,
            untrusted_data_sanitized=any_sanitized,
            remaining_session_budget=MAX_TURNS_PER_SESSION - user_turns - 1,
        )
