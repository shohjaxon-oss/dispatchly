"""Evidence span grounding verification.

Verifies that every entity or number claimed by the extractor is physically
present in the raw text at the claimed character offsets.
"""

from __future__ import annotations

from typing import Any


def verify_evidence_spans(
    raw_text: str,
    evidence_spans: list[dict[str, Any]],
    extracted_data: dict[str, Any],
    message_type: str = "load_offer",
) -> tuple[list[dict[str, Any]], dict[str, float], bool]:
    """Validates evidence spans against raw text.

    Returns:
        (verified_spans, calibrated_confidence_scores, needs_review)

    """
    if not raw_text:
        return [], {"overall": 0.0}, True

    text_len = len(raw_text)
    verified_spans: list[dict[str, Any]] = []
    field_match_flags: dict[str, bool] = {}

    for span in evidence_spans:
        field = span.get("field", "")
        start = span.get("char_start", -1)
        end = span.get("char_end", -1)
        snippet = span.get("text_snippet", "")

        # Boundary checks
        if start < 0 or end > text_len or start >= end:
            continue

        # Extract actual slice from raw text
        actual_slice = raw_text[start:end]

        # Check exact or trimmed match
        is_exact = actual_slice == snippet
        is_clean_match = actual_slice.strip() == snippet.strip()

        if is_exact or is_clean_match:
            verified_spans.append({
                "field": field,
                "char_start": start,
                "char_end": end,
                "text_snippet": actual_slice,
                "verified": True,
            })
            field_match_flags[field] = True
        else:
            # Fallback search if LLM offset was off by a few characters
            found_idx = raw_text.find(snippet)
            if found_idx != -1 and len(snippet) > 1:
                verified_spans.append({
                    "field": field,
                    "char_start": found_idx,
                    "char_end": found_idx + len(snippet),
                    "text_snippet": snippet,
                    "verified": True,
                })
                field_match_flags[field] = True

    # Calibrate confidence scores based on physical verification
    confidence_scores: dict[str, float] = {}
    core_fields = ["origin", "destination", "rate", "equipment"]

    for field in core_fields:
        if field_match_flags.get(field):
            confidence_scores[field] = 0.95
        elif extracted_data.get(field) or (
            field in ("origin", "destination") and (extracted_data.get(field) or {}).get("city")
        ):
            # Extracted without span grounding -> low confidence
            confidence_scores[field] = 0.40
        else:
            confidence_scores[field] = 0.0

    # For non-freight messages (check calls, payment notices, other), high confidence if no spurious load data
    if message_type in ("check_call_request", "payment_notice", "other"):
        if not extracted_data.get("origin") and not extracted_data.get("destination"):
            overall_conf = 0.95
            needs_review = False
        else:
            overall_conf = 0.40
            needs_review = True
    else:
        matched_count = sum(1 for f in core_fields if field_match_flags.get(f))
        if matched_count == len(core_fields):
            overall_conf = 0.95
        else:
            overall_conf = round(matched_count / len(core_fields), 2)
        needs_review = overall_conf < 0.75 or not field_match_flags.get("origin") or not field_match_flags.get("destination")

    confidence_scores["overall"] = overall_conf
    return verified_spans, confidence_scores, needs_review

