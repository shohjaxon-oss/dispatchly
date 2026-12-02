# Known Gaps & Remediation Roadmap (Updated 2026-12-02)

Tracked against the 2026-11-28 Full Audit (`commit ac25cc4`) and Step 08 completion:

## P0 / Critical Architecture & Security Gaps
1. **Alembic Migrations & Real PostgreSQL (`Z1`):** Migrations `0001_initial_schema.py` and `0002_domain_schema.py` cover 16 core tables; Step 04–08 ORM tables (ingestion, extraction, verification, telegram, documents, notifications, invoicing, compliance, radar, public_api) still need Alembic revisions and `testcontainers` PostgreSQL integration tests (currently unit tests mock `AsyncSession`).
2. **RLS Enforcement (`Z1`):** PostgreSQL RLS policies expect `current_setting('app.org_id')`, which must be executed per-request via `SET LOCAL app.org_id` under a non-superuser app role.
3. **Auth & Middleware Durability (`Z1`):** Replace `python-jose` (CVE advisories) with `PyJWT`, move rate-limiting and `X-Idempotency-Key` stores from in-memory dicts to Redis, and add DB immutability triggers on `audit_log`.
4. **Inbound & Telegram Webhook Secrets (`Z2`, `Z5`):** Make inbound webhook signatures & timestamps strictly mandatory in all environments, and remove dev fallback secrets.
5. **Mock/Stub Defaults in Production Paths (`Z2`–`Z4`):**
   - `MockOcrDriver` is currently wired as default OCR (`Z2`).
   - Extraction engine uses regex patterns instead of live LLM calls (`Z3`).
   - `VerificationService` defaults to `MockFMCSAClient()`, `RoutingService` uses a 20-city gazetteer + `1.22` circuity factor, and `FuelPriceService` uses constant `$3.582` (`Z4`).
   - Run `python scripts/no_fakes_guard.py` to audit remaining fake defaults.
6. **Notification & Scheduler Workers (`Z5`):** Email and Telegram delivery workers and recurring `arq` check-call/expiry cron jobs are defined at service level and require live worker scheduling.
7. **Full-Text Search Indexes (`Z1`/`Z6`):** `search_service.py` currently filters with `ILIKE`; production 1M-row p95 targets require PostgreSQL `tsvector` + `pg_trgm` GIN indexes in Alembic.
8. **Billing & Release Hardening (`Z7`):** Billing (`BillingView.tsx`), analytics admin, load tests, and backup restore drills arrive in Steps 09–10.
