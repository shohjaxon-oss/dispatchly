# AI Extraction Cost & Performance Budget

* Target Step: Step 05 (Real AI Extraction)
* Target Cost: < $0.003 / inbound message
* Latency Target: p50 < 800ms, p95 < 2200ms

## 1. Token Economics

A standard inbound broker email contains approximately 200–450 characters (60–120 tokens). Including prompt isolation delimiters, the schema instructions, and JSON completion:

| Stage | Input Tokens | Output Tokens | Total Tokens | Cost per Item (Est. $0.30/1M In, $1.20/1M Out) |
|---|---|---|---|---|
| Classification | 150 | 10 | 160 | $0.000057 |
| Structured Extraction | 400 | 140 | 540 | $0.000288 |
| Grounding & Drafting | 250 | 120 | 370 | $0.000219 |
| **Total Pipeline** | **800** | **270** | **1,070** | **$0.000564** |

## 2. Monthly Budget per Dispatcher

At an average workload of 150 incoming broker emails per dispatcher per business day:
* Monthly volume: ~3,300 messages.
* Raw LLM inference cost: ~$1.86 / dispatcher / month.
* Well below the target ceiling of $15.00 / seat / month.

## 3. Circuit Breaker Limits

* Max tokens per extraction: 1,500 tokens.
* Timeout: 5.0 seconds.
* Concurrency limit: 10 parallel extractions per tenant.
* If circuit trips: extraction marks record as `needs_review` and alert is sent to operations.
