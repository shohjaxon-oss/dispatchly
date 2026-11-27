# ADR 0007: Human-in-the-Loop Outbound Email & Communication Architecture

* Status: Accepted
* Date: 2026-11-27
* Deciders: Platform Architecture & Dispatch Operations

## Context and Problem Statement

Freight dispatching involves fast-paced electronic negotiation between dispatchers and freight brokers. While AI models can draft interest emails, counter-proposals, and acceptance confirmations, fully autonomous sending creates severe financial and reputational liability:
1. Hallucinated rates or commitment to unprofitable lanes.
2. Inadvertent legal commitments (e.g. accepting load tenders without equipment availability).
3. Spoofing or phishing through automated mailboxes.

We need a secure architecture governing how AI drafts are produced, verified, reviewed, and transmitted.

## Decision Drivers

* **Financial Safeguards**: Dispatchers must never send ungrounded numbers or unapproved binding rates.
* **Auditability & Traceability**: Every outbound message must be permanently tracked in a tamper-evident audit log with the approving user ID.
* **Transactional Reliability**: Outbound transmissions must use a transactional outbox to ensure zero duplicate sends or lost messages during network drops.

## Decision Outcome

Chosen: **Mandatory Human-in-the-Loop (HITL) with Pre-flight Numerical Verification and Transactional Outbox Engine.**

### Architectural Rules:
1. **AI Proposes, Human Disposes**:
   - The extraction and drafting system generates candidate reply drafts (`interest`, `counter`, `decline`).
   - Under no circumstances does the system auto-send an outbound message.
   - An explicit button click by an authenticated user is required.
2. **Fact Sheet & Number Grounding**:
   - Before a draft can be presented to the user, `backend/app/services/extraction/drafting.py` runs a numerical audit.
   - Every single number, dollar amount, or mileage figure in the draft is verified against the extracted load facts. Any draft containing an ungrounded number is rejected before reaching the UI.
3. **Audit Trail**:
   - Every draft approval invokes `AuditService.log_action` with action `outbound_draft.approved`.
   - The user ID, timestamp, destination email, and exact message content are hashed and linked to the cryptographic chain.
4. **Outbox Pattern**:
   - Approved drafts are stored in the `outbox_event` table in the same database transaction.
   - Background workers (`backend/app/workers/`) deliver messages with exponential backoff and idempotency keys (`idempotency_key = f"draft-approve-{extraction_id}-{draft_key}"`).
