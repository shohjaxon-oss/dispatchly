"""Unit tests for offline validators, gazetteer lookup, and drafting grounding."""

from __future__ import annotations

from datetime import UTC, datetime
import pytest

from app.services.extraction.drafting import (
    build_fact_sheet,
    extract_numbers_from_text,
    generate_reply_drafts,
)
from app.services.extraction.evidence_verifier import verify_evidence_spans
from app.services.extraction.validators import (
    normalize_equipment,
    normalize_rate,
    normalize_weight,
    parse_relative_date,
    resolve_broker_entity,
    resolve_city_state,
    validate_chronology,
)


class TestValidators:
    @pytest.mark.parametrize(
        "city,state,zip_code,expected_city,expected_state,expected_zip",
        [
            ("Chicago", "IL", "60601", "Chicago", "IL", "60601"),
            ("chicago", None, None, "Chicago", "IL", None),
            ("Dallas", "TX", "75001", "Dallas", "TX", "75001"),
            ("UnknownPlace", "ZZ", "invalid", "Unknownplace", None, None),
            ("Atlanta", "GA", "30301-1234", "Atlanta", "GA", "30301-1234"),
        ],
    )
    def test_resolve_city_state(self, city, state, zip_code, expected_city, expected_state, expected_zip):
        c, s, z = resolve_city_state(city, state, zip_code)
        assert c == expected_city
        assert s == expected_state
        assert z == expected_zip

    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("53' dry van", "dry_van"),
            ("VAN", "dry_van"),
            ("53V", "dry_van"),
            ("reefer", "reefer"),
            ("53R", "reefer"),
            ("flatbed", "flatbed"),
            ("stepdeck", "step_deck"),
            ("power only", "power_only"),
            ("box truck", "box_truck"),
            ("unknown_trailer", "other"),
            (None, "other"),
        ],
    )
    def test_normalize_equipment(self, raw, expected):
        assert normalize_equipment(raw) == expected

    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("38,000 lbs", 38000),
            ("42k lbs", 42000),
            ("42.5k", 42500),
            ("20 tons", 40000),
            (35000, 35000),
            ("invalid", None),
            ("150,000 lbs", None),  # exceeds 120,000 lbs limit
        ],
    )
    def test_normalize_weight(self, raw, expected):
        assert normalize_weight(raw) == expected

    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("$2,450.00", 2450.0),
            ("2450", 2450.0),
            ("$1800", 1800.0),
            (2100.5, 2100.5),
            ("-500", None),
            ("contact for rate", None),
        ],
    )
    def test_normalize_rate(self, raw, expected):
        assert normalize_rate(raw) == expected

    def test_parse_relative_date_and_chronology(self):
        ref = datetime(2026, 11, 27, 10, 0, tzinfo=UTC)
        tomorrow = parse_relative_date("tomorrow", ref_time=ref)
        assert tomorrow is not None
        assert tomorrow.day == 28

        pickup = parse_relative_date("11/28/2026", ref_time=ref)
        delivery = parse_relative_date("11/29/2026", ref_time=ref)
        assert validate_chronology(pickup, delivery) is True
        assert validate_chronology(delivery, pickup) is False  # Delivery before pickup fails

    def test_resolve_broker_entity(self):
        text = "Broker: C.H. Robinson, MC# 248762, DOT 1234567, Call John at (312) 555-0199 or email rep@chrobinson.com"
        broker = resolve_broker_entity(text)
        assert broker["name"] == "C.H. Robinson"
        assert broker["mc_number"] == "248762"
        assert broker["dot_number"] == "1234567"
        assert broker["rep_phone"] == "(312) 555-0199"
        assert broker["rep_email"] == "rep@chrobinson.com"


class TestEvidenceAndDrafting:
    def test_verify_evidence_spans(self):
        text = "Origin: Chicago, IL to Dallas, TX. Rate $2450. Van 38,000 lbs."
        spans = [
            {"field": "origin", "char_start": 8, "char_end": 19, "text_snippet": "Chicago, IL"},
            {"field": "rate", "char_start": 40, "char_end": 45, "text_snippet": "$2450"},
            {"field": "hallucinated", "char_start": 100, "char_end": 120, "text_snippet": "Nonexistent"},
        ]
        ext_data = {
            "origin": {"city": "Chicago", "state": "IL"},
            "destination": {"city": "Dallas", "state": "TX"},
            "rate_total_usd": 2450.0,
            "equipment": "dry_van",
        }
        verified, conf, needs_review = verify_evidence_spans(text, spans, ext_data)
        assert len(verified) == 2
        assert conf["origin"] == 0.95
        assert conf["rate"] == 0.95

    def test_draft_generator_verifies_numbers(self):
        ext_data = {
            "origin": {"city": "Chicago", "state": "IL"},
            "destination": {"city": "Dallas", "state": "TX"},
            "rate_total_usd": 2400.0,
            "equipment": "dry_van",
            "reference_numbers": ["LD-8899"],
        }
        fact_sheet = build_fact_sheet(ext_data)
        assert 2400.0 in fact_sheet["verified_numbers"]

        drafts = generate_reply_drafts(fact_sheet)
        assert "Chicago, IL to Dallas, TX" in drafts["interest"]
        assert "$2400" in drafts["interest"]

        # If a draft attempts to introduce an unauthorized number, it must be rejected
        fact_sheet_tampered = fact_sheet.copy()
        fact_sheet_tampered["verified_numbers"] = [9999.0]  # Missing 2400
        with pytest.raises(ValueError, match="ungrounded"):
            generate_reply_drafts(fact_sheet_tampered)
