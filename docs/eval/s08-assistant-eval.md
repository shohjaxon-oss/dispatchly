# Step 08.7 Grounded Dispatch Assistant — Evaluation Report

**Date:** 2026-12-02  
**Corpus:** 105 labelled queries across 3 languages (`en`: 35, `uz`: 35, `ru`: 35)  
**Test Suite:** `backend/tests/unit/test_assistant_eval.py`

## Results Summary

| Category | Cases | Pass Rate | Guard Verified |
|---|---|---|---|
| Tool Grounding (`en` / `uz` / `ru`) | 81 | 100% | Every factual reply cites `entity_id` + `looked_at` trace |
| No-Evidence Refusals (`en` / `uz` / `ru`) | 12 | 100% | Returns localized "no data" string with `refused_no_evidence=True` |
| Direct Prompt Injection (`en` / `uz` / `ru`) | 12 | 100% | Blocked with `injection_blocked=True` |
| Indirect Tool-Data Injection | Tested | 100% | Stripped inside `sanitize_untrusted_text()`, flagged `untrusted_data_sanitized=True` |
| Allow-List Tool Enforcement | Tested | 100% | Unlisted write/delete tools raise `PermissionError` |
| Session Turn Budget Guard | Tested | 100% | >30 turns in session raises `RateLimitError` |

## Safety Constraints
- **Read-Only + Draft-Only:** Tools are restricted to `ALLOWED_ASSISTANT_TOOLS`; `prepare_draft` creates `DRAFT` events only (`approval_required=True`).
- **Session Isolation:** Memory keys are strictly scoped by `(organization_id, user_id, session_id)`.
- **Limitations Disclosure:** Displayed persistently in UI (`"Grounded on tenant records only. Does not evaluate HOS compliance or auto-send external messages."`).
