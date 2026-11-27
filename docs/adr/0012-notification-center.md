# ADR 0012: Notification Center & Multi-Channel Event Delivery

- **Status:** Accepted
- **Date:** 2026-11-27
- **Author:** YOLBARS Core Team
- **Context:** TASK 08.1 — Notification center (Branch: `s08-notifications`)

---

## 1. Context & Problem Statement

Logistics dispatchers operate in high-frequency, time-critical environments where vital updates (e.g., driver emergency reports, critical broker status downgrades, late loads, expiring compliance documents) require immediate visibility. Conversely, low-priority alerts can cause alert fatigue if not batched, quieted, or filtered.

Previously, YOLBARS had isolated notifications with no centralized catalog, no channel preference management, no quiet-hours enforcement, and no delivery audit trail.

---

## 2. Decision & Architecture

### 2.1 Versioned Event Catalog (`EventCatalog`)
All platform events that trigger notifications are registered in a declarative, versioned catalog:

| Event Type | Severity | Default Channels | Bypass Quiet Hours | Bypass Digest | Recipient Rule |
|---|---|---|---|---|---|
| `driver_problem_report` | `critical` | in_app, telegram, email | Yes | Yes | `role:dispatcher,role:admin` |
| `load_late` | `warning` | in_app, telegram | No | No | `role:dispatcher` |
| `broker_status_change` | `warning` | in_app, email | No | No | `role:dispatcher,role:admin` |
| `document_missing_or_expiring` | `warning` | in_app, email | No | No | `role:dispatcher,role:admin` |
| `message_needs_review` | `info` | in_app | No | No | `role:dispatcher` |
| `draft_failed_or_bounced` | `error` | in_app, email | No | Yes | `role:dispatcher` |
| `job_failed` | `error` | in_app, email | No | Yes | `role:admin` |
| `budget_threshold_reached` | `critical` | in_app, email | Yes | Yes | `role:admin,role:owner` |

### 2.2 Deduplication Key (`dedupe_key`)
To eliminate duplicate alerts from repeated webhooks or periodic pollers:
- Format: `{event_type}:{organization_id}:{resource_id}:{state_or_bucket}`
- If a notification with the same `dedupe_key` exists within the deduplication window (default: 60 minutes for identical state), new generation is suppressed, incrementing frequency counter.

### 2.3 Quiet Hours & Timezones
- Users define quiet hours (e.g. `22:00` to `07:00`) with their local timezone (IANA identifier, e.g. `America/Chicago`, `Asia/Tashkent`, `UTC`).
- Non-critical notifications arriving during quiet hours are marked `suppressed_quiet_hours` for external channels (email, telegram) and held or queued for morning dispatch.
- Events marked `bypass_quiet_hours: True` (such as `driver_problem_report` and `budget_threshold_reached`) immediately dispatch across all enabled channels.

### 2.4 Digest Mode & Rate Capping
- If `digest_mode: True`, non-critical alerts are queued for consolidated delivery.
- To prevent spam from runaway processes, a hard rate cap of 60 notifications per recipient per hour is enforced.

### 2.5 Delivery Pipeline & Outbox
- All notifications are persisted inside the active database transaction.
- External dispatch (email, telegram) leverages the transactional outbox worker with exponential backoff and retry caps (max 5 attempts).
- An append-only `NotificationDeliveryLog` records each attempt, outcome (`queued`, `sent`, `failed`, `suppressed`), and timestamp for complete admin observability.

### 2.6 Privacy & PII Boundary
- In accordance with `docs/GLOBAL_RULES.md`, notifications never expose raw driver personal phone numbers, payment bank details, or unredacted confidential IDs.
- Recipient visibility strictly enforces tenant and role-based permissions.

---

## 3. Consequences

- **Positive:** Centralized event dispatching, deterministic deduplication, respect for dispatcher sleep schedules, complete delivery auditability.
- **Negative:** Slightly increased database storage for delivery logs (mitigated by retention policy).
