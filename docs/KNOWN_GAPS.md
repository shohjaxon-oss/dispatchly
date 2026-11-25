# Known Gaps

Tracked from the Step 01 audit baseline (commit `73e8825`):

1. **No backend service:** There is no FastAPI application, PostgreSQL schema managed by Alembic, Redis/arq worker pool, or `/v1` API contract.
2. **Insecure legacy migration:** `supabase/migrations/20261124100514_create_yolbars_console_tables.sql` enables RLS with `USING (true)` / `WITH CHECK (true)` for `anon`, allowing unrestricted read/write/delete if deployed.
3. **No real authentication or RBAC:** Login currently sets a `localStorage` flag with no JWT verification, MFA, or tenant-scoped permissions.
4. **Hard-coded / fabricated outputs:**
   - `aiParser.ts` returns hard-coded defaults (`Chicago -> Dallas`, `$2450`, `0.91` confidence).
   - `fmcsa.ts` uses an internal mock table and name heuristics instead of official FMCSA data with provenance and `"unknown"` states.
   - `calculator.ts`, `MarketIntelView.tsx`, and `LoadHubView.tsx` rely on hard-coded rates, lanes, and sample loads.
   - `FloatingChatWidget.tsx`, `ConnectEmailModal.tsx`, and `StripeCheckoutModal.tsx` simulate responses with `setTimeout` and prefilled form data.
5. **Personal data and third-party branding in source:** Competitor name/logo (`Numeo`), replica comments, personal email/name, and test card placeholders exist in source files (scheduled for removal in Task 01.2).
6. **TypeScript, guard, dependency, and test gaps:**
   - `npm run typecheck` fails with 5 TypeScript errors across `FloatingChatWidget.tsx`, `NewLoadModal.tsx`, and `dataService.ts`.
   - `npm run guard` (`scripts/guard.js`) emits 297 warnings and exits `0`.
   - `npm audit --omit=dev` flags a high advisory in transitive `ws`.
   - Zero automated unit, integration, or E2E tests; no CI workflow.
7. **No AI evaluation or safety controls:** No golden dataset, no prompt-injection tests, no outbox approval audit trail, and no PII scrubbing.
8. **No observability, backups, or deployment runbooks:** No Sentry/OpenTelemetry, no load tests, no restore drill, and repository visibility is currently public (manual human action required to make private).
