# Truth Register

Last verified: 2026-11-25 (Task 01.2 cleanup)
Rule: If a capability is not backed by a real backend and a passing automated test, its status MUST be **Demo** or **Not started**.

| Feature | Status | Evidence (file / test) | Target Step | Notes |
|---|---|---|---|---|
| Authentication & RBAC | Not started | `src/components/LoginPage.tsx` (shows "Sign-in not connected yet" outside DEMO mode) | Steps 02–03 | Fake login removed; demo bypass available only when `VITE_DEMO_MODE=true` |
| Persistence & Tenant Isolation | Not started | `src/lib/dataService.ts`, `supabase/migrations/20261124100514_create_yolbars_console_tables.sql` | Steps 02–03 | Returns `[]` outside DEMO mode; legacy migration still needs replacement in Step 02 |
| Load Intake (Load Hub / Radar / Paste / Email) | Not started | `src/components/LoadHubView.tsx`, `src/components/LoadRadarView.tsx`, `src/components/NewLoadModal.tsx` | Steps 03–04 | Honest empty states outside DEMO mode; fake email connect flow removed |
| AI Extraction & Drafting | Not started | `src/lib/aiParser.ts`, `src/components/AIHubView.tsx` | Steps 05, 08 | Returns empty/null with 0 confidence when unextracted; fake chat widget removed outside DEMO mode |
| Broker Verification (FMCSA) | Not started | `src/lib/fmcsa.ts`, `src/components/LoadCard.tsx` | Step 06 | Always returns `UNKNOWN` with color-blind-safe badge until backend FMCSA API arrives |
| Profit & Route Calculator | Demo | `src/lib/calculator.ts` | Step 06 | Pure math from explicit inputs only; no hard-coded lane averages or fuel prices |
| Market Intel | Not started | `src/components/MarketIntelView.tsx` | Step 06 | Renders map with "Not enough data" / "Not connected yet" outside DEMO mode |
| Driver Bot (Telegram) | Not started | `src/components/DriverPanel.tsx` | Step 07 | UI shell only; no Telegram webhook or `aiogram` worker yet |
| Documents (Rate Con / BOL / POD) | Not started | `src/components/DownloadsModal.tsx` | Steps 03–04, 07 | Empty state only; no object storage or OCR yet |
| Supervisor Analytics & Shift Reports | Demo | `src/components/SupervisorPanel.tsx` | Step 08 | Client-side shell only; fabricated reply-time formula removed (`—`) |
| Billing & Entitlements | Not started | `src/components/BillingView.tsx` | Step 09 | Fake Stripe checkout modal removed; shows honest unconnected state |
| Notifications & Email Outreach | Not started | `src/components/Sidebar.tsx`, `src/components/SettingsView.tsx` | Steps 04, 08 | Empty state (`0` notifications); no outreach channel connected |
| Search | Not started | `src/components/LoadHubView.tsx` | Step 03 | UI controls only until backend search API arrives |
| Backend API (`/v1`) & Workers | Not started | None | Step 02 | `/backend` directory and Alembic schema not created yet |
| DEMO Mode Guard & Truth Gates | Real | `vite.config.ts`, `src/components/DemoBanner.tsx`, `tests/claims/run-claims.mjs` | Step 01 | `vite build --mode production` fails if `VITE_DEMO_MODE=true`; demo seeds isolated in `src/demo/` |
