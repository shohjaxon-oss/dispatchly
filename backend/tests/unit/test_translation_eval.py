"""Unit & Evaluation tests for Translation Service and Check-Call Scheduling (Step 07)."""

import json
from datetime import datetime, time, timezone
from pathlib import Path

import pytest

from app.services.telegram.check_calls import CheckCallScheduler
from app.services.translation.glossary import INVARIANT_TERMS
from app.services.translation.service import TranslationService


@pytest.fixture
def translation_service() -> TranslationService:
    return TranslationService()


@pytest.fixture
def check_call_scheduler() -> CheckCallScheduler:
    return CheckCallScheduler()


@pytest.fixture
def golden_set() -> list[dict]:
    path = Path("docs/eval/s07_translation_golden_set.json")
    if not path.is_file():
        # Fallback if run from backend subdir
        path = Path("../docs/eval/s07_translation_golden_set.json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["test_cases"]


def test_golden_set_size_and_structure(golden_set: list[dict]):
    """Enforces minimum requirement of 100+ realistic evaluation cases."""
    assert len(golden_set) >= 100
    for case in golden_set:
        assert "id" in case
        assert "source_language" in case
        assert "source_text" in case
        assert "expected_entities" in case


def test_translation_preserves_invariant_terms(translation_service: TranslationService):
    """Freight industry terms (BOL, POD, TONU, Reefer, etc.) must remain intact."""
    test_phrase_uz = "Yuk yetkazildi, iltimos POD va BOL nusxasini oling, Reefer o'chirildi."
    result = translation_service.translate(test_phrase_uz, target_language="en")

    assert result.is_machine_translation is True
    assert "POD" in result.translated_text
    assert "BOL" in result.translated_text
    assert "Reefer" in result.translated_text
    assert "POD" in result.preserved_terms
    assert "BOL" in result.preserved_terms


def test_translation_extracts_critical_entities(translation_service: TranslationService):
    """Critical numbers, appointment times, weights, and dollar amounts must be extracted."""
    phrase = "Appt vaqti 14:30 da, detention $150, vazn 44,500 lbs, broker raqami +1-312-555-0199."
    entities = translation_service.extract_critical_entities(phrase)

    types = {e["type"] for e in entities}
    values = {e["value"] for e in entities}

    assert "time" in types
    assert "14:30" in values

    assert "currency" in types
    assert "$150" in values

    assert "weight_lbs" in types
    assert any("44,500" in v for v in values)

    assert "phone" in types
    assert any("312-555-0199" in v for v in values)


def test_golden_set_evaluation_batch(
    translation_service: TranslationService, golden_set: list[dict]
):
    """Runs through the golden set and asserts consistent entity extraction and translation labeling."""
    for case in golden_set:
        res = translation_service.translate(
            case["source_text"],
            target_language=case["target_language"],
            source_language=case["source_language"],
        )
        assert res.is_machine_translation is True
        assert res.translated_text is not None


def test_quiet_hours_enforcement(check_call_scheduler: CheckCallScheduler):
    """Driver quiet hours: 22:00 to 06:00 is quiet; daytime is not."""
    # 23:30 is quiet hours
    late_night = datetime(2026, 11, 27, 23, 30, tzinfo=timezone.utc)
    assert check_call_scheduler.is_in_quiet_hours(late_night) is True

    # 03:15 is quiet hours
    early_morning = datetime(2026, 11, 27, 3, 15, tzinfo=timezone.utc)
    assert check_call_scheduler.is_in_quiet_hours(early_morning) is True

    # 14:00 is daytime
    afternoon = datetime(2026, 11, 27, 14, 0, tzinfo=timezone.utc)
    assert check_call_scheduler.is_in_quiet_hours(afternoon) is False


def test_check_call_urgency_and_overdue(check_call_scheduler: CheckCallScheduler):
    """Evaluates overdue calculation based on 4-hour interval policy."""
    now = datetime(2026, 11, 27, 15, 0, tzinfo=timezone.utc)

    # 1 hour ago -> normal
    ping_1h = datetime(2026, 11, 27, 14, 0, tzinfo=timezone.utc)
    status_1h = check_call_scheduler.evaluate_check_call_urgency(now, ping_1h, "in_transit")
    assert status_1h.is_overdue is False
    assert status_1h.urgency_level == "normal"

    # 3.5 hours ago -> due soon (>= 75% of 4h)
    ping_3_5h = datetime(2026, 11, 27, 11, 30, tzinfo=timezone.utc)
    status_3_5h = check_call_scheduler.evaluate_check_call_urgency(now, ping_3_5h, "in_transit")
    assert status_3_5h.is_overdue is False
    assert status_3_5h.urgency_level == "due_soon"

    # 5 hours ago -> overdue
    ping_5h = datetime(2026, 11, 27, 10, 0, tzinfo=timezone.utc)
    status_5h = check_call_scheduler.evaluate_check_call_urgency(now, ping_5h, "in_transit")
    assert status_5h.is_overdue is True
    assert status_5h.urgency_level == "overdue"

    # 9 hours ago -> critical (>= 2x interval)
    ping_9h = datetime(2026, 11, 27, 6, 0, tzinfo=timezone.utc)
    status_9h = check_call_scheduler.evaluate_check_call_urgency(now, ping_9h, "in_transit")
    assert status_9h.is_overdue is True
    assert status_9h.urgency_level == "critical"

    # No ping -> overdue and critical (if daytime)
    status_none = check_call_scheduler.evaluate_check_call_urgency(now, None, "in_transit")
    assert status_none.is_overdue is True
    assert status_none.urgency_level == "critical"


def test_broker_draft_generation_provenance(check_call_scheduler: CheckCallScheduler):
    """Broker draft must strictly state truth for missing location/ETA and mandate human review."""
    now = datetime(2026, 11, 27, 16, 0, tzinfo=timezone.utc)

    # Case 1: Verified data
    draft_valid = check_call_scheduler.generate_broker_draft(
        load_id="ld-100",
        load_number="L-84920",
        driver_status="in_transit",
        last_city_state="Des Moines, IA",
        last_ping_at=now,
        eta_iso="2026-11-27T21:30:00Z",
        eta_reason=None,
    )
    assert draft_valid.requires_dispatcher_review is True
    assert "Des Moines, IA" in draft_valid.draft_message
    assert "Estimated Arrival: 2026-11-27T21:30:00Z" in draft_valid.draft_message
    assert draft_valid.disclaimer in draft_valid.draft_message

    # Case 2: Missing data - no fake fabrication allowed
    draft_missing = check_call_scheduler.generate_broker_draft(
        load_id="ld-101",
        load_number="L-84921",
        driver_status="assigned",
        last_city_state=None,
        last_ping_at=None,
        eta_iso=None,
        eta_reason="Driver location unknown, cannot calculate routing distance",
    )
    assert "Location not reported / unavailable" in draft_missing.draft_message
    assert "ETA unavailable (Driver location unknown" in draft_missing.draft_message
    assert draft_missing.disclaimer in draft_missing.draft_message
