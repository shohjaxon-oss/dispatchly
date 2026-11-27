"""Check-Call Scheduling & Broker Draft Generation Service (Step 07).

Provides automated check-call scheduling, driver quiet hours enforcement,
overdue status escalation, and broker update draft generation with human-in-the-loop review.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timezone
from typing import Any


# Default quiet hours: 22:00 to 06:00 (10 PM to 6 AM)
DEFAULT_QUIET_START = time(22, 0)
DEFAULT_QUIET_END = time(6, 0)

# Default check-call interval in hours during active transit
DEFAULT_TRANSIT_INTERVAL_HOURS = 4


@dataclass(frozen=True)
class CheckCallStatus:
    is_quiet_hours: bool
    is_overdue: bool
    last_ping_at: datetime | None
    hours_since_last_ping: float | None
    next_check_due_at: datetime | None
    urgency_level: str  # "normal", "due_soon", "overdue", "critical"


@dataclass(frozen=True)
class BrokerCheckCallDraft:
    load_id: str
    load_number: str
    driver_status: str
    last_known_location: str
    last_reported_at: str
    eta_text: str
    draft_message: str
    requires_dispatcher_review: bool = True
    disclaimer: str = "[DRAFT - DISPATCHER REVIEW REQUIRED BEFORE SENDING TO BROKER]"


class CheckCallScheduler:
    """Manages check-call schedules, quiet hours, and broker draft generation."""

    def is_in_quiet_hours(
        self,
        dt: datetime,
        quiet_start: time = DEFAULT_QUIET_START,
        quiet_end: time = DEFAULT_QUIET_END,
    ) -> bool:
        """Determines whether the given datetime falls within quiet hours (e.g. 22:00 to 06:00)."""
        current_time = dt.time()
        if quiet_start > quiet_end:
            # Spans midnight (e.g., 22:00 to 06:00)
            return current_time >= quiet_start or current_time < quiet_end
        return quiet_start <= current_time < quiet_end

    def evaluate_check_call_urgency(
        self,
        current_time: datetime,
        last_ping_at: datetime | None,
        load_status: str,
        interval_hours: int = DEFAULT_TRANSIT_INTERVAL_HOURS,
    ) -> CheckCallStatus:
        """Calculates overdue status and quiet hours for a driver on an active load."""
        quiet = self.is_in_quiet_hours(current_time)

        if not last_ping_at:
            return CheckCallStatus(
                is_quiet_hours=quiet,
                is_overdue=True,
                last_ping_at=None,
                hours_since_last_ping=None,
                next_check_due_at=current_time,
                urgency_level="critical" if not quiet else "normal",
            )

        elapsed_seconds = (current_time - last_ping_at).total_seconds()
        elapsed_hours = max(0.0, elapsed_seconds / 3600.0)

        is_overdue = elapsed_hours >= interval_hours

        if elapsed_hours >= interval_hours * 2:
            urgency = "critical"
        elif is_overdue:
            urgency = "overdue"
        elif elapsed_hours >= interval_hours * 0.75:
            urgency = "due_soon"
        else:
            urgency = "normal"

        return CheckCallStatus(
            is_quiet_hours=quiet,
            is_overdue=is_overdue,
            last_ping_at=last_ping_at,
            hours_since_last_ping=round(elapsed_hours, 2),
            next_check_due_at=datetime.fromtimestamp(
                last_ping_at.timestamp() + interval_hours * 3600, tz=timezone.utc
            ),
            urgency_level=urgency,
        )

    def generate_broker_draft(
        self,
        load_id: str,
        load_number: str,
        driver_status: str,
        last_city_state: str | None,
        last_ping_at: datetime | None,
        eta_iso: str | None,
        eta_reason: str | None,
        custom_notes: str | None = None,
    ) -> BrokerCheckCallDraft:
        """Generates a truthful, verified check-call draft for the dispatcher to send to the broker.

        Strictly avoids fabrication:
        - If location is missing -> 'Location not reported / unavailable'
        - If ETA is missing -> explicit explanation why ETA is unavailable
        """
        loc_str = last_city_state if last_city_state else "Location not reported / unavailable"
        time_str = last_ping_at.strftime("%Y-%m-%d %H:%M UTC") if last_ping_at else "No recent pings"

        if eta_iso:
            eta_display = f"Estimated Arrival: {eta_iso}"
        else:
            eta_display = f"ETA unavailable ({eta_reason or 'No verified routing data'})"

        lines = [
            f"Update for Load #{load_number}:",
            f"• Current Status: {driver_status.upper().replace('_', ' ')}",
            f"• Last Reported Location: {loc_str} (as of {time_str})",
            f"• {eta_display}",
        ]
        if custom_notes:
            lines.append(f"• Driver Notes: {custom_notes}")

        lines.append("")
        lines.append("[DRAFT - DISPATCHER REVIEW REQUIRED BEFORE SENDING TO BROKER]")

        return BrokerCheckCallDraft(
            load_id=load_id,
            load_number=load_number,
            driver_status=driver_status,
            last_known_location=loc_str,
            last_reported_at=time_str,
            eta_text=eta_display,
            draft_message="\n".join(lines),
            requires_dispatcher_review=True,
        )
