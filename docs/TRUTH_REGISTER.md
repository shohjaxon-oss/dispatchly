# Truth Register

Last verified: 2026-11-25 (Step 03: Domain Model, State Machine, REST API & Frontend Integration complete)
Rule: If a capability is not backed by a real backend and a passing automated test, its status MUST be **Demo** or **Not started**.

| Feature | Status | Evidence (file / test) | Target Step | Notes |
|---|---|---|---|---|
| Authentication & RBAC | Real | `backend/app/api/v1/auth.py`, `backend/tests/unit/test_rbac_routes.py`, `backend/tests/unit/test_totp.py` | Step 02 | Real JWT (HS256/RS256/JWKS), TOTP MFA (RFC 6238), invite acceptance flow, 100% RBAC route classification |
| Persistence & Tenant Isolation | Real | `backend/alembic/versions/0001_initial_schema.py`, `backend/alembic/versions/0002_domain_schema.py`, `backend/app/models/` | Steps 02–03 | PostgreSQL 16 schema, Alembic migrations, 10 domain models with composite FKs, tenant RLS policies (`organization_id = current_setting('app.org_id')::uuid`) |
| Domain Schema & Benchmarks | Real | `backend/app/models/domain.py`, `docs/perf/s03-explain.md`, `backend/tests/unit/test_domain_models.py` | Step 03 | Carrier, Driver, Equipment, Broker, Load, Stop, RateItem, Assignment, Event models; 100k benchmark explain plans documented |
| Pure Load State Machine | Real | `backend/app/core/state_machine.py`, `backend/tests/unit/test_state_machine.py` | Step 03 | Validates forward sequential transitions, booked & picked_up guard requirements, supervisor-only reverse transitions; tested via hypothesis |
| Domain Services & REST API | Real | `backend/app/services/`, `backend/app/api/v1/`, `backend/tests/unit/test_domain_services.py` | Step 03 | CRUD and cursor pagination for Carriers, Drivers, Equipment, Brokers, Loads; multi-stop routing; dashboard metrics; optimistic locking |
| Frontend Foundation & Real API | Real | `src/api/`, `src/context/AuthContext.tsx`, `src/lib/queryClient.ts` | Step 03 | TanStack Query, typed REST client matching OpenAPI, in-memory token management, zero localStorage business data |
| Load Hub & Live Dispatch Board | Real | `src/components/LoadHubView.tsx`, `src/components/LoadDetailDrawer.tsx` | Step 03 | Live load list, multi-stop routing timeline, rate breakdown, driver & equipment assignment, real status transitions with RFC 9457 errors |
| Fleet & Broker Management | Real | `src/components/CarriersModal.tsx`, `src/components/DriversModal.tsx`, `src/components/EquipmentModal.tsx`, `src/components/BrokersModal.tsx` | Step 03 | Real carrier, driver roster, tractor/trailer, and broker rep CRUD modal dialogs |
| Backend API (`/v1`) & Workers | Real | `backend/app/main.py`, `backend/app/workers/main.py`, `backend/Dockerfile`, `docker-compose.yml` | Step 02 | FastAPI 0.115, asyncpg pool, lifespan management, arq background worker, multi-stage Docker build |
| Cryptographic Audit Trail | Real | `backend/app/services/audit_service.py`, `backend/tests/unit/test_audit_chain.py` | Step 02 | HMAC-SHA256 hash chaining, deterministic JSON serialization, automated tamper-detection verify_chain |
| Transactional Outbox Engine | Real | `backend/app/services/outbox_service.py`, `backend/tests/unit/test_outbox.py` | Step 02 | Same-transaction event recording, skip-locked batch worker fetching, retry count & DLQ escalation |
| Platform Layer & Standards | Real | `backend/app/core/middleware.py`, `backend/schemas/errors.py`, `backend/tests/unit/test_platform.py` | Step 02 | RFC 9457 Problem Details, X-Request-Id tracing, Token-bucket rate limiting, X-Idempotency-Key caching |
| Load Intake (Automated Radar / Forwarding) | Not started | `src/components/LoadRadarView.tsx`, `src/components/OnboardingView.tsx` | Steps 04–05 | Automated monitoring and inbound mailbox arrive in Steps 04–05; honest empty states |
| AI Extraction & Drafting | Not started | `src/lib/aiParser.ts`, `src/components/AIHubView.tsx` | Steps 05, 08 | Structured LLM extraction and approved drafting arrive in Step 05; honest empty state |
| Broker Verification (FMCSA) | Not started | `src/lib/fmcsa.ts` | Step 06 | Returns UNKNOWN with color-blind-safe badge until live FMCSA backend arrives in Step 06 |
| Market Intel & Pricing | Not started | `src/components/MarketIntelView.tsx` | Step 08 | DAT/Truckstop rate intelligence map arrives in Step 08; honest empty state |
| Driver Bot (Telegram) | Not started | `src/components/DriverPanel.tsx` | Step 07 | Driver webhook bot with photo intake arrives in Step 07 |
| Documents (Rate Con / BOL / POD) | Not started | `src/components/DownloadsModal.tsx` | Steps 04, 07 | Document uploads and S3 object storage integration arrive in Steps 04 & 07 |
| Billing & Entitlements | Not started | `src/components/BillingView.tsx` | Step 09 | Real billing arrives in Step 09 |
| Notifications & Outreach | Not started | `src/components/Sidebar.tsx`, `src/components/SettingsView.tsx` | Steps 04, 08 | Notification hub and live email outreach arrive in Steps 04 & 08 |
| DEMO Mode Guard & Truth Gates | Real | `vite.config.ts`, `src/components/DemoBanner.tsx`, `tests/claims/run-claims.mjs` | Step 01 | `vite build --mode production` fails if `VITE_DEMO_MODE=true`; demo seeds isolated in `src/demo/` |
