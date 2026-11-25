# Truth Register

Last verified: 2026-11-25 (Step 02: Backend foundation complete)
Rule: If a capability is not backed by a real backend and a passing automated test, its status MUST be **Demo** or **Not started**.

| Feature | Status | Evidence (file / test) | Target Step | Notes |
|---|---|---|---|---|
| Authentication & RBAC | Real | `backend/app/api/v1/auth.py`, `backend/tests/unit/test_rbac_routes.py`, `backend/tests/unit/test_totp.py` | Step 02 | Real JWT (HS256/RS256/JWKS), TOTP MFA (RFC 6238), invite acceptance flow, 100% RBAC route classification |
| Persistence & Tenant Isolation | Real | `backend/alembic/versions/0001_initial_schema.py`, `backend/app/models/` | Step 02 | PostgreSQL 16 schema, Alembic migrations, tenant RLS policies (`organization_id = current_setting('app.org_id')::uuid`) |
| Backend API (`/v1`) & Workers | Real | `backend/app/main.py`, `backend/app/workers/main.py`, `backend/Dockerfile`, `docker-compose.yml` | Step 02 | FastAPI 0.115, asyncpg pool, lifespan management, arq background worker, multi-stage Docker build |
| Cryptographic Audit Trail | Real | `backend/app/services/audit_service.py`, `backend/tests/unit/test_audit_chain.py` | Step 02 | HMAC-SHA256 hash chaining, deterministic JSON serialization, automated tamper-detection verify_chain |
| Transactional Outbox Engine | Real | `backend/app/services/outbox_service.py`, `backend/tests/unit/test_outbox.py` | Step 02 | Same-transaction event recording, skip-locked batch worker fetching, retry count & DLQ escalation |
| Platform Layer & Standards | Real | `backend/app/core/middleware.py`, `backend/schemas/errors.py`, `backend/tests/unit/test_platform.py` | Step 02 | RFC 9457 Problem Details, X-Request-Id tracing, Token-bucket rate limiting, X-Idempotency-Key caching |
| Load Intake (Load Hub / Radar / Paste / Email) | Not started | `src/components/LoadHubView.tsx`, `src/components/LoadRadarView.tsx`, `src/components/NewLoadModal.tsx` | Steps 03–04 | Honest empty states outside DEMO mode; fake email connect flow removed |
| AI Extraction & Drafting | Not started | `src/lib/aiParser.ts`, `src/components/AIHubView.tsx` | Steps 05, 08 | Returns empty/null with 0 confidence when unextracted; fake chat widget removed outside DEMO mode |
| Broker Verification (FMCSA) | Not started | `src/lib/fmcsa.ts`, `src/components/LoadCard.tsx` | Step 06 | Always returns `UNKNOWN` with color-blind-safe badge until backend FMCSA API arrives |
| Profit & Route Calculator | Demo | `src/lib/calculator.ts` | Step 06 | Pure math from explicit inputs only; no hard-coded lane averages or fuel prices |
| Market Intel | Not started | `src/components/MarketIntelView.tsx` | Step 06 | Renders map with "Not enough data" / "Not connected yet" outside DEMO mode |
| Driver Bot (Telegram) | Not started | `src/components/DriverPanel.tsx` | Step 07 | UI shell only; no Telegram webhook or `aiogram` worker yet |
| Documents (Rate Con / BOL / POD) | Not started | `src/components/DownloadsModal.tsx` | Steps 03–04, 07 | Empty state only; MinIO S3 container ready in docker-compose |
| Supervisor Analytics & Shift Reports | Demo | `src/components/SupervisorPanel.tsx` | Step 08 | Client-side shell only; fabricated reply-time formula removed (`—`) |
| Billing & Entitlements | Not started | `src/components/BillingView.tsx` | Step 09 | Fake Stripe checkout modal removed; shows honest unconnected state |
| Notifications & Email Outreach | Not started | `src/components/Sidebar.tsx`, `src/components/SettingsView.tsx` | Steps 04, 08 | Mailpit container ready in docker-compose for local outreach testing |
| Search | Not started | `src/components/LoadHubView.tsx` | Step 03 | UI controls only until backend search API arrives in Step 03 |
| DEMO Mode Guard & Truth Gates | Real | `vite.config.ts`, `src/components/DemoBanner.tsx`, `tests/claims/run-claims.mjs` | Step 01 | `vite build --mode production` fails if `VITE_DEMO_MODE=true`; demo seeds isolated in `src/demo/` |
