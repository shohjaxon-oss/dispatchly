# ADR 0013: Tenant-Isolated Full-Text & Fuzzy Global Search

- **Status:** Accepted
- **Date:** 2026-11-27
- **Author:** Dispatchly Core Team
- **Context:** TASK 08.2 — Global search & Command palette (`s08-search`)

---

## 1. Context & Requirements

Dispatchers work under intense time constraints where they must rapidly retrieve:
1. Loads by load number, reference number, pickup/delivery cities.
2. Brokers and motor carriers by legal name, MC#, or USDOT#.
3. Drivers by full name or phone number.
4. Messages and ingested communications by subject or content snippet.
5. Uploaded freight documents (Rate Cons, BOLs, PODs) by filename or extracted text.

The system requires:
- Sub-50ms p95 latency across multi-tenant tables scaling to millions of rows.
- Strict tenant scoping (`organization_id`).
- Role-based visibility (e.g. viewers cannot access restricted financial or sensitive documents).
- Fuzzy search tolerance for typos (e.g. "Ch Robinson" -> "C.H. Robinson").

---

## 2. Decision & Architecture

### 2.1 Indexing & Query Strategy
- **PostgreSQL Full-Text Search (FTS):** GIN indexes on `to_tsvector('english', ...)` for linguistic searching across textual fields.
- **pg_trgm Extension:** GIN trigram indexes (`gin_trgm_ops`) on identifier columns (`mc_number`, `dot_number`, `load_number`, `name`, `full_name`) enabling fast similarity queries (`%` operator and `ILIKE`) without sequential scans.
- **Cross-Engine Compatibility:** For local development and in-memory test environments (SQLite), the service provides an equivalent tokenized matching adapter ensuring consistent behavior.

### 2.2 Permissions & Multi-Tenant Boundaries
- Every search query applies `WHERE organization_id = :org_id` before evaluating search expressions.
- Role-based filtering:
  - Financial amounts and billing records are omitted for non-accounting roles.
  - Restricted compliance/driver documents are withheld from unprivileged roles.

### 2.3 Command Palette (Cmd/Ctrl+K)
- Single keyboard-driven entry point accessible anywhere in the application.
- Combines live search results with instant navigation shortcuts ("Create Load", "Go to Inbox", "Filter by MC#").
- Strict adherence to the 3-color design token system (`#FFFFFF`, `#131B2B`, `#7D8798`), zero box-shadows, zero scale transforms.

---

## 3. Performance Budget & Measurement
- **Target p95:** < 50ms for queries up to 1M rows with index support.
- **Rate Limit:** 120 queries/minute per user.
- **Timeout:** 2.5s statement timeout on search queries to prevent resource exhaustion.
