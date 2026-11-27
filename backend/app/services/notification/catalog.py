"""Notification Event Catalog — Versioned declarations of all platform notification events."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Literal

SeverityType = Literal["info", "warning", "critical", "error"]


@dataclass(frozen=True)
class EventSpec:
    event_type: str
    version: int
    severity: SeverityType
    default_channels: tuple[str, ...]
    bypass_quiet_hours: bool
    bypass_digest: bool
    recipients_rule: str  # role:dispatcher, role:admin, role:owner, role:all
    dedupe_window_seconds: int = 3600


EVENT_CATALOG: dict[str, EventSpec] = {
    "driver_problem_report": EventSpec(
        event_type="driver_problem_report",
        version=1,
        severity="critical",
        default_channels=("in_app", "telegram", "email"),
        bypass_quiet_hours=True,
        bypass_digest=True,
        recipients_rule="role:dispatcher,role:admin",
        dedupe_window_seconds=1800,
    ),
    "load_late": EventSpec(
        event_type="load_late",
        version=1,
        severity="warning",
        default_channels=("in_app", "telegram"),
        bypass_quiet_hours=False,
        bypass_digest=False,
        recipients_rule="role:dispatcher",
        dedupe_window_seconds=3600,
    ),
    "broker_status_change": EventSpec(
        event_type="broker_status_change",
        version=1,
        severity="warning",
        default_channels=("in_app", "email"),
        bypass_quiet_hours=False,
        bypass_digest=False,
        recipients_rule="role:dispatcher,role:admin",
        dedupe_window_seconds=7200,
    ),
    "document_missing_or_expiring": EventSpec(
        event_type="document_missing_or_expiring",
        version=1,
        severity="warning",
        default_channels=("in_app", "email"),
        bypass_quiet_hours=False,
        bypass_digest=False,
        recipients_rule="role:dispatcher,role:admin",
        dedupe_window_seconds=86400,
    ),
    "message_needs_review": EventSpec(
        event_type="message_needs_review",
        version=1,
        severity="info",
        default_channels=("in_app",),
        bypass_quiet_hours=False,
        bypass_digest=False,
        recipients_rule="role:dispatcher",
        dedupe_window_seconds=1800,
    ),
    "draft_failed_or_bounced": EventSpec(
        event_type="draft_failed_or_bounced",
        version=1,
        severity="error",
        default_channels=("in_app", "email"),
        bypass_quiet_hours=False,
        bypass_digest=True,
        recipients_rule="role:dispatcher",
        dedupe_window_seconds=3600,
    ),
    "job_failed": EventSpec(
        event_type="job_failed",
        version=1,
        severity="error",
        default_channels=("in_app", "email"),
        bypass_quiet_hours=False,
        bypass_digest=True,
        recipients_rule="role:admin",
        dedupe_window_seconds=1800,
    ),
    "budget_threshold_reached": EventSpec(
        event_type="budget_threshold_reached",
        version=1,
        severity="critical",
        default_channels=("in_app", "email"),
        bypass_quiet_hours=True,
        bypass_digest=True,
        recipients_rule="role:admin,role:owner",
        dedupe_window_seconds=86400,
    ),
}


def get_event_spec(event_type: str) -> EventSpec:
    """Return catalog specification for event type, or fallback generic info event."""
    if event_type in EVENT_CATALOG:
        return EVENT_CATALOG[event_type]
    return EventSpec(
        event_type=event_type,
        version=1,
        severity="info",
        default_channels=("in_app",),
        bypass_quiet_hours=False,
        bypass_digest=False,
        recipients_rule="role:dispatcher",
        dedupe_window_seconds=3600,
    )


def generate_dedupe_key(
    event_type: str,
    organization_id: uuid.UUID,
    resource_id: str | None = None,
    state: str | None = None,
) -> str:
    """Construct deterministic deduplication key."""
    res = resource_id or "global"
    st = state or "default"
    return f"{event_type}:{organization_id}:{res}:{st}"
