# Dispatchly — US Freight Dispatch Workstation

**Status:** Active Development (Pre-Pilot; see [`docs/TRUTH_REGISTER.md`](docs/TRUTH_REGISTER.md) and [`docs/KNOWN_GAPS.md`](docs/KNOWN_GAPS.md) for verified vs. partial/mock subsystems).

---

## Honest Architecture & Readiness Summary

Dispatchly provides a FastAPI (`/v1`) backend and React + TypeScript frontend for freight dispatch workflows:

### What Is Working & Verified (Unit / Component Scope)
- **Domain Schema & State Machine:** Multi-stop loads, rate items, assignments, carrier/driver/equipment/broker CRUD, and deterministic forward/reverse load state transitions (`backend/app/core/state_machine.py`).
- **Cryptographic Audit Chain & Transactional Outbox:** HMAC-SHA256 chained `AuditLog` and outbox event recording (`backend/app/services/audit_service.py`, `outbox_service.py`).
- **Step 08 Feature Modules:**
  - **08.1 Notifications (`backend/app/services/notification/`):** Versioned event catalog, deduplication, timezone quiet hours, digest mode, rate capping, in-app drawer & preferences modal. *(Email/Telegram outbound workers are queued/pending.)*
  - **08.2 Global Search (`backend/app/services/search_service.py`):** Tenant-scoped cross-entity search, viewer role masking, and `Cmd/Ctrl+K` Command Palette UI. *(Uses SQLAlchemy `ILIKE`; PostgreSQL `tsvector`/`pg_trgm` migrations arrive in Z1/Z6.)*
  - **08.3 Invoicing & Factoring Packets (`backend/app/services/invoicing/`):** Race-safe gap-free numbering, deterministic `en`/`uz`/`ru` PDFs, Step 07 BOL+POD packet completeness, null-on-missing detention/layover claims, manual payment tracking & AR aging.
  - **08.4 Compliance Vault (`backend/app/services/compliance/`):** Versioned carrier documents, human confirmation gate before expiry alerts trigger, configurable `30/14/7` day offsets, onboarding PDF packet builder, opt-in privacy-gated driver credentials.
  - **08.5 Saved Lane Radar & Broker Scorecards (`backend/app/services/radar/`):** Matches strictly against tenant's own ingested loads; broker scorecards with `n`, `period_days`, and `insufficient_data` states (`docs/METRICS.md`).
  - **08.6 Next-Load Deadhead Assistant (`backend/app/services/next_load/`):** Profit-ranked candidate loads with explicit assumptions, `hos_evaluated=False` + visible HOS disclaimer, and draft-only assignments.
  - **08.7 Grounded Assistant (`backend/app/services/assistant/`):** Allow-listed read-only (+ draft-only) tenant tools, untrusted output sanitization, citations + looked-at trace, no-evidence refusal, 105-query `uz`/`ru`/`en` eval & injection suite.
  - **08.8 Public API, Webhooks & Export (`backend/app/services/public_api/`):** Hashed API keys with rotation/revocation and 100% route scope matrix, SSRF/DNS-rebinding defense, HMAC replay protection, auto-disable after 5 failures, CSV/JSON export & CSV dry-run import.

### Known Critical Gaps Before Production / Pilot (`docs/KNOWN_GAPS.md`)
1. **PostgreSQL & RLS Execution:** Only 2 Alembic migrations (`0001`, `0002`, 16 tables) exist; newer Step 04–08 tables need Alembic migrations, and `SET LOCAL app.org_id` + real PostgreSQL (`testcontainers`) tests must replace mocked unit DB sessions (`Z1`).
2. **Mock/Stub Integrations:** Extraction currently uses structured regex (`Z3`), OCR defaults to `MockOcrDriver` (`Z2`), and FMCSA/Routing/EIA Fuel use local benchmarks/fixtures (`Z4`). Run `python scripts/no_fakes_guard.py` to list all remaining defaults.
3. **Security Hardening:** Inbound webhook signature enforcement (`Z2`), Redis-backed rate limiting/idempotency, and `python-jose` replacement (`Z1`).

---

## Running Locally

### Frontend
```bash
npm ci
npm run lint
npm run typecheck
npm run guard
npm run check-deps
npm test
npm run build
```

### Backend
```bash
cd backend
uv sync --extra dev
uv run pytest tests/unit/ -v --no-header --no-cov
uv run ruff check .
```
