"""Offline validators for US geographic gazetteer, relative date/time resolution, units, and entity resolution."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any

# 50 US States + DC 2-letter postal abbreviations
US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
    "DC"
}

# Major US freight hub cities mapped to states for deterministic gazetteer lookup
MAJOR_US_FREIGHT_CITIES = {
    "chicago": "IL",
    "dallas": "TX",
    "fort worth": "TX",
    "houston": "TX",
    "atlanta": "GA",
    "los angeles": "CA",
    "ontario": "CA",
    "indianapolis": "IN",
    "columbus": "OH",
    "cleveland": "OH",
    "memphis": "TN",
    "nashville": "TN",
    "kansas city": "MO",
    "st. louis": "MO",
    "louisville": "KY",
    "phoenix": "AZ",
    "denver": "CO",
    "charlotte": "NC",
    "allentown": "PA",
    "harrisburg": "PA",
    "philadelphia": "PA",
    "pittsburgh": "PA",
    "detroit": "MI",
    "milwaukee": "WI",
    "minneapolis": "MN",
    "jacksonville": "FL",
    "savannah": "GA",
    "seattle": "WA",
    "portland": "OR",
    "salt lake city": "UT",
    "el paso": "TX",
    "laredo": "TX",
    "san antonio": "TX",
    "newark": "NJ",
    "baltimore": "MD",
    "richmond": "VA",
}

EQUIPMENT_ALIASES = {
    "v": "dry_van",
    "van": "dry_van",
    "dry van": "dry_van",
    "53v": "dry_van",
    "53 van": "dry_van",
    "53' van": "dry_van",
    "53' dry van": "dry_van",
    "van 53": "dry_van",
    "dry_van": "dry_van",
    "r": "reefer",
    "reefer": "reefer",
    "refrigerated": "reefer",
    "53r": "reefer",
    "f": "flatbed",
    "flat": "flatbed",
    "flatbed": "flatbed",
    "fb": "flatbed",
    "sd": "step_deck",
    "stepdeck": "step_deck",
    "step_deck": "step_deck",
    "step deck": "step_deck",
    "po": "power_only",
    "power only": "power_only",
    "power_only": "power_only",
    "box truck": "box_truck",
    "straight truck": "box_truck",
    "box_truck": "box_truck",
    "hotshot": "hotshot",
    "hot shot": "hotshot",
}


def resolve_city_state(
    city: str | None,
    state: str | None,
    postal_code: str | None = None,
) -> tuple[str | None, str | None, str | None]:
    """Validates and resolves US city, state abbreviation, and ZIP code without guessing."""
    res_city = city.strip().title() if city else None
    res_state = state.strip().upper() if state else None
    res_zip = postal_code.strip() if postal_code else None

    # Validate state
    if res_state and res_state not in US_STATES:
        res_state = None

    # If state is missing but city is known freight hub, resolve state
    if not res_state and res_city:
        matched_state = MAJOR_US_FREIGHT_CITIES.get(res_city.lower())
        if matched_state:
            res_state = matched_state

    # Validate 5-digit US ZIP format
    if res_zip and not re.match(r"^\d{5}(-\d{4})?$", res_zip):
        res_zip = None

    return res_city, res_state, res_zip


def normalize_equipment(raw_equip: str | None) -> str:
    """Normalizes raw equipment string to standard enum or 'other'."""
    if not raw_equip:
        return "other"
    cleaned = raw_equip.strip().lower()
    return EQUIPMENT_ALIASES.get(cleaned, "other")


def normalize_weight(raw_weight: str | int | float | None) -> int | None:
    """Normalizes weight to standard integer pounds (lbs). Returns None if invalid."""
    if raw_weight is None:
        return None
    if isinstance(raw_weight, (int, float)):
        val = int(raw_weight)
        return val if 0 <= val <= 120000 else None

    text = str(raw_weight).lower().replace(",", "").replace("#", "")
    # Check for 'k' or 'k lbs' (e.g. 38k, 42.5k)
    k_match = re.search(r"(\d+(?:\.\d+)?)\s*k\b", text)
    if k_match:
        val = int(float(k_match.group(1)) * 1000)
        return val if 0 <= val <= 120000 else None

    # Check for tons (e.g. 20 tons -> 40,000 lbs)
    ton_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:ton|tons)\b", text)
    if ton_match:
        val = int(float(ton_match.group(1)) * 2000)
        return val if 0 <= val <= 120000 else None

    # Check for direct number
    num_match = re.search(r"(\d{2,6})", text)
    if num_match:
        val = int(num_match.group(1))
        return val if 0 <= val <= 120000 else None

    return None


def normalize_rate(raw_rate: str | int | float | None) -> float | None:
    """Normalizes dollar rate to standard positive float capped at $50,000. Returns None if invalid."""
    if raw_rate is None:
        return None
    if isinstance(raw_rate, (int, float)):
        val = float(raw_rate)
        return round(val, 2) if 0 < val <= 50000.0 else None

    text = str(raw_rate).strip()
    if text.startswith("-") or "-" in text:
        return None

    cleaned = text.replace("$", "").replace(",", "").strip()
    match = re.search(r"(\d+(?:\.\d{1,2})?)", cleaned)
    if match:
        val = float(match.group(1))
        return round(val, 2) if 0 < val <= 50000.0 else None

    return None


def parse_relative_date(
    date_str: str | None,
    ref_time: datetime | None = None,
) -> datetime | None:
    """Resolves relative date expressions ('tomorrow', 'today', 'next monday') against ref_time."""
    if not date_str:
        return None

    if ref_time is None:
        ref_time = datetime.now(UTC)

    cleaned = date_str.strip().lower()

    # Direct ISO parsing
    try:
        return datetime.fromisoformat(cleaned.replace("z", "+00:00"))
    except ValueError:
        pass

    # Standard MM/DD or MM/DD/YYYY
    slash_match = re.match(r"^(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?$", cleaned)
    if slash_match:
        month = int(slash_match.group(1))
        day = int(slash_match.group(2))
        year = int(slash_match.group(3)) if slash_match.group(3) else ref_time.year
        if year < 100:
            year += 2000
        try:
            return datetime(year, month, day, 8, 0, tzinfo=UTC)
        except ValueError:
            return None

    if "today" in cleaned:
        return ref_time.replace(hour=8, minute=0, second=0, microsecond=0)
    if "tomorrow" in cleaned:
        tomorrow = ref_time + timedelta(days=1)
        return tomorrow.replace(hour=8, minute=0, second=0, microsecond=0)

    # Days of week
    days = {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6
    }
    for day_name, day_idx in days.items():
        if day_name in cleaned:
            current_day = ref_time.weekday()
            days_ahead = (day_idx - current_day) % 7
            if days_ahead == 0 and "next" in cleaned:
                days_ahead = 7
            target = ref_time + timedelta(days=days_ahead)
            return target.replace(hour=8, minute=0, second=0, microsecond=0)

    return None


def validate_chronology(pickup_dt: datetime | None, delivery_dt: datetime | None) -> bool:
    """Returns True if pickup is before or equal to delivery. Returns False if contradiction."""
    if pickup_dt is None or delivery_dt is None:
        return True
    return pickup_dt <= delivery_dt


def resolve_broker_entity(
    text: str,
    sender_email: str | None = None,
) -> dict[str, str | None]:
    """Resolves broker MC#, DOT#, company name, and contact rep from text and headers."""
    result: dict[str, str | None] = {
        "name": None,
        "mc_number": None,
        "dot_number": None,
        "rep_name": None,
        "rep_email": sender_email,
        "rep_phone": None,
    }

    # MC number: e.g. MC 248762, MC# 123456
    mc_match = re.search(r"\bMC\s*#?\s*(\d{5,7})\b", text, re.IGNORECASE)
    if mc_match:
        result["mc_number"] = mc_match.group(1)

    # DOT number: e.g. DOT# 1234567
    dot_match = re.search(r"\bDOT\s*#?\s*(\d{6,8})\b", text, re.IGNORECASE)
    if dot_match:
        result["dot_number"] = dot_match.group(1)

    # Phone number
    phone_match = re.search(r"\(?\b[2-9]\d{2}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", text)
    if phone_match:
        result["rep_phone"] = phone_match.group(0)

    # Rep email in text if not provided
    if not result["rep_email"]:
        email_match = re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b", text)
        if email_match:
            result["rep_email"] = email_match.group(0)

    # Well-known broker name patterns
    broker_keywords = [
        ("C.H. Robinson", ["c.h. robinson", "ch robinson"]),
        ("Total Quality Logistics", ["total quality logistics", "tql"]),
        ("Echo Global Logistics", ["echo global logistics", "echo logistics"]),
        ("Coyote Logistics", ["coyote logistics", "coyote"]),
        ("Mode Transportation", ["mode transportation", "mode logistics"]),
        ("Landstar", ["landstar"]),
        ("Arrive Logistics", ["arrive logistics", "arrive"]),
        ("RXO", ["rxo"]),
        ("Worldwide Express", ["worldwide express"]),
        ("BNSF Logistics", ["bnsf logistics"]),
    ]
    lower_text = text.lower()
    for formal_name, aliases in broker_keywords:
        if any(alias in lower_text for alias in aliases):
            result["name"] = formal_name
            break

    return result
