# Truth Register

Last verified: 2026-11-25 (Step 01 baseline)
Rule: If a capability is not backed by a real backend and a passing automated test, its status MUST be **Demo** or **Not started**.

| Feature | Status | Evidence (file / test) | Target Step | Notes |
|---|---|---|---|---|
| Authentication & RBAC | Demo | `src/components/LoginPage.tsx`, `src/App.tsx` (localStorage flag; any click enters) | Steps 02–03 | No JWT/MFA/role checks; to be gated/replaced with "Not connected yet" outside DEMO mode in 01.2 |
| Persistence & Tenant Isolation | Demo | `src/lib/dataService.ts`, `supabase/migrations/20261124100514_create_yolbars_console_tables.sql` | Steps 02–03 | Client-side `localStorage` only; existing Supabase migration grants `anon` `USING (true)` and is unused |
| Load Intake (Load Hub / Radar / Paste / Email) | Demo | `src/components/LoadHubView.tsx`, `src/components/LoadRadarView.tsx`, `src/components/NewLoadModal.tsx`, `src/components/ConnectEmailModal.tsx` | Steps 03–04 | Hard-coded `SAMPLE_LOADS`, `setTimeout` delays, no inbound webhook or DB |
| AI Extraction & Drafting | Demo | `src/lib/aiParser.ts`, `src/components/AIHubView.tsx`, `src/components/FloatingChatWidget.tsx` | Steps 05, 08 | Regex/default fallback (`Chicago -> Dallas $2450`, fake 91% confidence) and canned chat replies |
| Broker Verification (FMCSA) | Demo | `src/lib/fmcsa.ts` | Step 06 | Mock lookup + name heuristics; defaults unknown brokers unsafely |
| Profit & Route Calculator | Demo | `src/lib/calculator.ts` | Step 06 | Hard-coded `$3.85/gal` diesel and static distance estimates; no routing API or EIA feed |
| Market Intel | Demo | `src/components/MarketIntelView.tsx` | Step 06 | Hard-coded lanes/areas/rates rendered over map tiles |
| Driver Bot (Telegram) | Demo | `src/components/DriverPanel.tsx` | Step 07 | Browser simulator only; no real Telegram Bot API webhook or `aiogram` worker |
| Documents (Rate Con / BOL / POD) | Not started | None (UI placeholders only in `DriverPanel.tsx` / `DownloadsModal.tsx`) | Steps 03–04, 07 | No S3-compatible object storage, OCR, or virus-scan pipeline |
| Supervisor Analytics & Shift Reports | Demo | `src/components/SupervisorPanel.tsx` | Step 08 | Computed in browser from sample/local data, not SQL views over real events |
| Billing & Entitlements | Demo | `src/components/BillingView.tsx`, `src/components/StripeCheckoutModal.tsx` | Step 09 | Static pricing UI + fake Stripe modal with prefilled card fields |
| Notifications & Email Outreach | Demo | `src/components/Sidebar.tsx`, `src/components/ConnectEmailModal.tsx` | Steps 04, 08 | Static badge/popover and `setTimeout` simulation |
| Search | Demo | `src/components/LoadHubView.tsx`, `src/lib/dataService.ts` | Step 03 | Client-side filtering over local array only |
| Backend API (`/v1`) & Workers | Not started | None | Step 02 | No `/backend` directory, no FastAPI app, no Redis/arq worker, no Alembic |
