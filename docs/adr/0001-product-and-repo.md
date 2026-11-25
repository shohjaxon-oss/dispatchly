# ADR 0001: Product Identity, Target Customer, and Repository Policy

- **Status:** Accepted
- **Date:** 2026-11-25

## Context

The initial prototype (`73e8825`) copied visual branding, naming (`Numeo Spot`), and replica comments from a competitor, committed personal details into source, and presented client-side mock data as live operational intelligence.

## Decision

1. **Product Name:** Use **YOLBARS** as the working product name across repository governance, branding, and codebase (with earlier workspace alias `LGS Dispatch` retired/standardized until final commercial trademark verification).
2. **Target Customer:** US-freight dispatch and BPO operations teams (including Tashkent-based and international night-shift dispatch offices serving US motor carriers / MCs) requiring multi-carrier workflow, supervisor QA, and bilingual (`uz`/`ru` ↔ `en`) driver coordination.
3. **Repository Visibility:** The repository must be converted to **private** by the repository owner, and git history scrubbed or re-initialized from the cleaned baseline so personal data and internal strategy are not exposed publicly.
4. **Third-Party Brand Assets:** All competitor logos, names, UI replica comments, and unauthorized scraping are strictly prohibited.
5. **Truth-First Policy:** No fabricated scores, rates, verification statuses, or fake success flows. Unknown states surface explicitly as `null` / `"unknown"`, and any demo fixtures exist strictly behind `VITE_DEMO_MODE=true` with a permanent banner and never ship in production builds.

## Consequences

- Task 01.2 removes all competitor branding, personal data, and un-gated fake flows from the codebase.
- All subsequent steps (02–10) operate under `docs/GLOBAL_RULES.md` and update `docs/TRUTH_REGISTER.md`.
