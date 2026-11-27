# ADR 0006: LLM Provider Selection and Structured Extraction Architecture

* Status: Accepted
* Date: 2026-11-27
* Deciders: Platform Architecture & Security Core

## Context and Problem Statement

YOLBARS processes incoming freight communication (emails, rate confirmation PDFs, electronic load tenders) containing sensitive commercial terms, pricing agreements, shipper identities, and carrier data. The legacy prototype attempted client-side regex parsing with fabricated defaults.

We must select an LLM provider and extraction design that delivers:
1. Zero commercial data leakage or model training on customer data.
2. Strict adherence to our extraction schema (`docs/schema/extraction.v1.json`).
3. Complete defense against prompt injection and tool misuse.
4. Deterministic offline verification and calibration.

## Decision Drivers

* **Privacy & Compliance**: Inbound emails contain proprietary freight rates, customer contracts, and driver contact info.
* **Schema Compliance**: Model must emit valid JSON matching `extraction.v1.json` with zero tool calls.
* **Deterministic Fallback**: If an LLM call fails, system must keep message in `pending` state for human review or safe retry; never invent fallback data.
* **Cost & Latency**: Processing cost must remain below \$0.003 per incoming message; p95 latency under 2.5s.

## Considered Options

1. **Option 1: OpenAI / Anthropic / Gemini Enterprise with Zero Data Retention (ZDR)**
2. **Option 2: Self-hosted open-weights model (e.g. vLLM with Llama-3-8B / Qwen-2.5-7B)**
3. **Option 3: Consumer / Standard Tier API (Rejected immediately)**

## Decision Outcome

Chosen: **Option 1 (Enterprise API with contractual Zero Data Retention and Structured Outputs) with Option 2 abstraction layer.**

### Key Architectural Commitments:
1. **Zero Data Retention (ZDR)**:
   - Configured with providers under enterprise agreements where prompt/completion data is never retained on disk and never used to train or fine-tune models.
2. **No Tool Access**:
   - The extraction model is given **zero tools**. No web browsing, no code execution, no DB access. It is purely a bounded text-to-JSON transformation function.
3. **Structured Outputs**:
   - Inferences use strict JSON schema constraint (`response_format={"type": "json_schema", ...}`).
4. **Offline Evidence Span Grounding**:
   - The model must output exact character offsets (`[char_start, char_end]`) in the sanitized source text for each extracted entity.
   - The backend `evidence_verifier.py` checks that `source_text[char_start:char_end] == text_snippet`. If ground truth span does not match, the value is invalidated (`null`), confidence is set to 0, and `needs_review=True` is raised.
5. **Fail-Closed Policy**:
   - Network timeouts, schema validation failures, or unparseable outputs mark the extraction as `needs_review`. No fabricated fallback or synthetic defaults are ever permitted.
