"""ZDR-compatible OpenAI-schema LLM structured extraction client (ADR-0006)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import structlog

from app.core.config import get_settings

logger = structlog.get_logger(__name__)

_SYSTEM_PROMPT = (
    "You are a freight dispatch data extractor. Extract ONLY facts explicitly present "
    "in the message into JSON with keys: message_type, origin{city,state,zip}, "
    "destination{city,state,zip}, intermediate_stops[{city,state,sequence}], equipment, "
    "weight_lbs, length_ft, commodity, temperature_range, rate_total_usd, miles, "
    "broker{name,mc_number,dot_number}, reference_numbers, special_requirements. "
    "Use null for any field not explicitly stated. Never guess or invent defaults."
)


class LlmExtractionClient:
    """Async structured extraction client supporting OpenAI-compatible ZDR endpoints."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        zdr_enabled: bool | None = None,
    ) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.llm_api_key
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.model = model or settings.llm_model
        self.zdr_enabled = settings.llm_zdr_enabled if zdr_enabled is None else zdr_enabled

    @property
    def is_configured(self) -> bool:
        """Return True only when a non-empty API key is configured."""
        return bool(self.api_key and self.api_key.strip())

    async def extract_structured(self, cleaned_text: str) -> dict[str, Any] | None:
        """Call the configured LLM endpoint with ZDR headers/flags; return None on failure."""
        if not self.is_configured or not cleaned_text.strip():
            return None

        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": cleaned_text[:12000]},
            ],
        }
        if self.zdr_enabled:
            payload["store"] = False

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    headers=headers,
                )
                resp.raise_for_status()
                data = resp.json()
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            return parsed if isinstance(parsed, dict) else None
        except Exception as exc:
            logger.warning("llm_extraction_failed_fallback", error=str(exc))
            return None
