"""Core extraction service.

Classifies messages, extracts structured freight entities, validates via US gazetteer
and chronology, verifies physical evidence spans, and computes calibrated confidence scores.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from app.services.extraction.evidence_verifier import verify_evidence_spans
from app.services.extraction.llm_client import LlmExtractionClient
from app.services.extraction.sanitizer import sanitize_raw_input
from app.services.extraction.validators import (
    US_STATES,
    normalize_equipment,
    normalize_rate,
    normalize_weight,
    parse_relative_date,
    resolve_broker_entity,
    resolve_city_state,
    validate_chronology,
)


def classify_message_type(text: str) -> str:
    """Classifies inbound message into one of the canonical schema types."""
    lower = text.lower()

    if any(k in lower for k in ["rate confirmation", "ratecon", "rate agreement", "load confirmation", "broker carrier agreement"]):
        return "rate_confirmation"
    if any(k in lower for k in ["tender", "load tender", "tendered load"]):
        return "load_tender"
    if any(k in lower for k in ["check call", "check-call", "eta update", "current location", "driver status update"]):
        return "check_call_request"
    if any(k in lower for k in ["remittance", "payment notice", "settlement statement", "invoice paid"]):
        return "payment_notice"
    if any(k in lower for k in ["origin", "dest", "pickup", "delivery", "paying", "rate:", "van", "reefer", "flatbed", "load offer"]):
        return "load_offer"

    return "other"


class ExtractionService:
    """High-integrity structured extraction engine with offline deterministic grounding."""

    def __init__(self, llm_client: LlmExtractionClient | None = None) -> None:
        self.llm_client = llm_client or LlmExtractionClient()

    async def extract_async(
        self,
        raw_text: str,
        received_at: datetime | None = None,
        sender_email: str | None = None,
    ) -> dict[str, Any]:
        """Run ZDR LLM extraction when configured, grounded by deterministic verification."""
        base_result = self.extract(raw_text, received_at=received_at, sender_email=sender_email)
        llm_data = await self.llm_client.extract_structured(base_result["raw_text"])
        if not llm_data:
            base_result["extraction_provider"] = "deterministic_fallback"
            return base_result

        merged = dict(base_result["extracted_data"])
        for key in (
            "origin",
            "destination",
            "intermediate_stops",
            "equipment",
            "weight_lbs",
            "length_ft",
            "commodity",
            "temperature_range",
            "rate_total_usd",
            "miles",
            "broker",
            "reference_numbers",
            "special_requirements",
        ):
            if llm_data.get(key) is not None and merged.get(key) in (None, [], {}):
                merged[key] = llm_data[key]
        if merged.get("rate_total_usd") and merged.get("miles"):
            merged["rate_per_mile_usd"] = round(float(merged["rate_total_usd"]) / float(merged["miles"]), 2)

        verified_spans, confidence_scores, needs_review = verify_evidence_spans(
            raw_text=base_result["raw_text"],
            evidence_spans=base_result["evidence_spans"],
            extracted_data=merged,
            message_type=str(llm_data.get("message_type") or base_result["message_type"]),
        )
        return {
            "message_type": str(llm_data.get("message_type") or base_result["message_type"]),
            "extracted_data": merged,
            "confidence_scores": confidence_scores,
            "evidence_spans": verified_spans,
            "needs_review": needs_review,
            "raw_text": base_result["raw_text"],
            "extraction_provider": f"llm:{self.llm_client.model}",
        }

    def extract(
        self,
        raw_text: str,
        received_at: datetime | None = None,
        sender_email: str | None = None,
    ) -> dict[str, Any]:
        """Extracts structured freight data from raw input.

        All unextracted fields remain None without fabrication.
        """
        if received_at is None:
            received_at = datetime.now(UTC)

        cleaned_text = sanitize_raw_input(raw_text)
        message_type = classify_message_type(cleaned_text)

        # Initialize structured output schema fields
        origin_data: dict[str, Any] | None = None
        dest_data: dict[str, Any] | None = None
        equipment: str | None = None
        weight_lbs: int | None = None
        rate_total_usd: float | None = None
        miles: float | None = None
        commodity: str | None = None
        ref_numbers: list[str] = []
        special_requirements: list[str] = []
        evidence_spans: list[dict[str, Any]] = []

        # 1. Lane Extraction: Origin and Destination with spans
        lane_regex = re.compile(
            r"(?:from|origin|pickup|pu|route)?[:\s]*([A-Za-z.\s]+?)[,\s]+([A-Za-z]{2})\b\s*(?:to|->|-->|dest|del|delivery|drop)[:\s]+(?:to|dest|del|delivery|drop)?[:\s]*([A-Za-z.\s]+?)[,\s]+([A-Za-z]{2})\b",
            re.IGNORECASE,
        )
        lane_match = lane_regex.search(cleaned_text)

        prefix_strip = re.compile(r"^(?:from|origin|pickup|pu|to|dest|del|delivery|drop)[:\s]*", re.IGNORECASE)
        if lane_match:
            raw_orig_city = prefix_strip.sub("", lane_match.group(1)).strip()
            raw_orig_state = lane_match.group(2).upper().strip()
            raw_dest_city = prefix_strip.sub("", lane_match.group(3)).strip()
            raw_dest_state = lane_match.group(4).upper().strip()

            o_city, o_state, _ = resolve_city_state(raw_orig_city, raw_orig_state)
            d_city, d_state, _ = resolve_city_state(raw_dest_city, raw_dest_state)

            if o_state in US_STATES:
                origin_data = {
                    "city": o_city,
                    "state": o_state,
                    "postal_code": None,
                    "earliest_time": None,
                    "latest_time": None,
                }
                orig_span_text = f"{raw_orig_city}, {raw_orig_state}"
                orig_idx = cleaned_text.find(raw_orig_state, lane_match.start())
                if orig_idx != -1:
                    evidence_spans.append({
                        "field": "origin",
                        "char_start": lane_match.start(),
                        "char_end": orig_idx + 2,
                        "text_snippet": cleaned_text[lane_match.start() : orig_idx + 2],
                    })

            if d_state in US_STATES:
                dest_data = {
                    "city": d_city,
                    "state": d_state,
                    "postal_code": None,
                    "earliest_time": None,
                    "latest_time": None,
                }
                evidence_spans.append({
                    "field": "destination",
                    "char_start": lane_match.start(3),
                    "char_end": lane_match.end(4),
                    "text_snippet": cleaned_text[lane_match.start(3) : lane_match.end(4)],
                })

        # 2. Rate extraction
        rate_regex = re.compile(
            r"(?:paying|rate|all-in|flat|agreed rate)?[:\s]*\$\s*([0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]{2})?|[0-9]+(?:\.[0-9]{2})?)",
            re.IGNORECASE,
        )
        rate_match = rate_regex.search(cleaned_text)
        if rate_match:
            parsed_rate = normalize_rate(rate_match.group(1))
            if parsed_rate and parsed_rate >= 100:
                rate_total_usd = parsed_rate
                evidence_spans.append({
                    "field": "rate",
                    "char_start": rate_match.start(),
                    "char_end": rate_match.end(),
                    "text_snippet": cleaned_text[rate_match.start() : rate_match.end()],
                })

        # 3. Equipment extraction
        equip_regex = re.compile(
            r"\b(53\s*(?:dry[\s_]*)?van|dry[\s_]*van|53v|van\s*53|reefer|53r|refrigerated|flatbed|step[\s_]*deck|power[\s_]*only|box[\s_]*truck|hotshot)\b",
            re.IGNORECASE,
        )
        equip_match = equip_regex.search(cleaned_text)
        if equip_match:
            equipment = normalize_equipment(equip_match.group(1))
            evidence_spans.append({
                "field": "equipment",
                "char_start": equip_match.start(),
                "char_end": equip_match.end(),
                "text_snippet": cleaned_text[equip_match.start() : equip_match.end()],
            })

        # 4. Weight extraction
        weight_regex = re.compile(r"\b(\d{1,2}(?:\.\d+)?\s*k\s*lbs?|\d{1,3}(?:,\d{3})+\s*(?:lbs?|#)|\d{4,5}\s*(?:lbs?|#))\b", re.IGNORECASE)
        weight_match = weight_regex.search(cleaned_text)
        if weight_match:
            parsed_weight = normalize_weight(weight_match.group(1))
            if parsed_weight:
                weight_lbs = parsed_weight
                evidence_spans.append({
                    "field": "weight_lbs",
                    "char_start": weight_match.start(),
                    "char_end": weight_match.end(),
                    "text_snippet": cleaned_text[weight_match.start() : weight_match.end()],
                })

        # 5. Mileage extraction
        miles_regex = re.compile(r"\b(\d{1,4})\s*(?:miles|mi)\b", re.IGNORECASE)
        miles_match = miles_regex.search(cleaned_text)
        if miles_match:
            miles = float(miles_match.group(1))

        # 6. Dates extraction & relative parsing
        date_regex = re.compile(r"(?:pu|pickup|load|del|deliver|delivery)?[:\s]*((?:today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d{1,2}/\d{1,2}(?:/\d{2,4})?))", re.IGNORECASE)
        date_matches = list(date_regex.finditer(cleaned_text))
        if date_matches:
            first_dt = parse_relative_date(date_matches[0].group(1), ref_time=received_at)
            if first_dt and origin_data:
                origin_data["earliest_time"] = first_dt.isoformat()
            if len(date_matches) > 1 and dest_data:
                second_dt = parse_relative_date(date_matches[1].group(1), ref_time=received_at)
                if second_dt:
                    dest_data["earliest_time"] = second_dt.isoformat()

        # Validate chronology
        if origin_data and dest_data:
            o_time = datetime.fromisoformat(origin_data["earliest_time"]) if origin_data.get("earliest_time") else None
            d_time = datetime.fromisoformat(dest_data["earliest_time"]) if dest_data.get("earliest_time") else None
            if not validate_chronology(o_time, d_time):
                # Contradiction detected
                dest_data["earliest_time"] = None

        # 7. Broker Entity Resolution
        broker_entity = resolve_broker_entity(cleaned_text, sender_email=sender_email)

        # 8. Load reference numbers
        ref_regex = re.compile(r"\b(?:load\s*#?|order\s*#?|po\s*#?|ref\s*#?)\s*([A-Za-z0-9-_]+)", re.IGNORECASE)
        for ref_m in ref_regex.finditer(cleaned_text):
            val = ref_m.group(1).strip()
            if val and val.lower() not in ["the", "this"]:
                ref_numbers.append(val)

        length_match = re.search(r"\b(48|53)\s*(?:'|ft\b|foot\b|feet\b)", cleaned_text, re.IGNORECASE)
        extracted_length_ft = int(length_match.group(1)) if length_match else None

        extracted_data = {
            "origin": origin_data,
            "destination": dest_data,
            "intermediate_stops": [],
            "equipment": equipment,
            "weight_lbs": weight_lbs,
            "length_ft": extracted_length_ft,
            "commodity": commodity,
            "temperature_range": None,
            "rate_total_usd": rate_total_usd,
            "rate_per_mile_usd": round(rate_total_usd / miles, 2) if rate_total_usd and miles else None,
            "miles": miles,
            "broker": broker_entity,
            "reference_numbers": ref_numbers,
            "special_requirements": special_requirements,
        }

        # Verify physical evidence grounding
        verified_spans, confidence_scores, needs_review = verify_evidence_spans(
            raw_text=cleaned_text,
            evidence_spans=evidence_spans,
            extracted_data=extracted_data,
            message_type=message_type,
        )

        return {
            "message_type": message_type,
            "extracted_data": extracted_data,
            "confidence_scores": confidence_scores,
            "evidence_spans": verified_spans,
            "needs_review": needs_review,
            "raw_text": cleaned_text,
            "extraction_provider": "deterministic_fallback",
        }
