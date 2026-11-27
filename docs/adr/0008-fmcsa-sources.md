# ADR 0008: Official FMCSA Data Sources and Broker Verification Architecture

* Status: Accepted
* Date: 2026-11-27
* Deciders: Platform Architecture, Compliance & Carrier Operations

## Context and Problem Statement

Freight broker fraud, identity theft, and double-brokering cost US motor carriers hundreds of millions of dollars annually. Common vectors include:
1. Impersonating a legitimate broker using forged rate confirmations with fraudulent contact details.
2. Chameleon brokers operating with lapsed or revoked operating authority.
3. Operating without the federally mandated BMC-84 surety bond or BMC-85 trust fund agreement.

The legacy prototype used a client-side mock list (`src/lib/fmcsa.ts`) that defaulted unknown brokers to `AUTHORIZED` with a simulated bond. This is a severe compliance violation and was deleted.

We must define the official United States Department of Transportation (USDOT) / Federal Motor Carrier Safety Administration (FMCSA) data sources permitted for programmatic verification.

## Regulatory Foundation

Under **49 U.S.C. § 13906** and **MAP-21 § 32918** (effective October 1, 2013), all registered freight brokers and freight forwarders must maintain a minimum financial security of **$75,000** in the form of:
* Form BMC-84 (Broker's or Freight Forwarder's Surety Bond), or
* Form BMC-85 (Broker's or Freight Forwarder's Trust Fund Agreement).

Any broker operating with less than $75,000 bond or whose authority is revoked/inactive is unlawful to contract with.

## Evaluated Official Data Sources

### 1. Primary Source: FMCSA Query Central Mobile API (QCMobile)
* **Official URL**: `https://mobile.fmcsa.dot.gov/qc/services/carriers/`
* **Authority**: Federal Motor Carrier Safety Administration (DOT).
* **Access Model**: REST JSON over HTTPS with registered API Web Services Key (`webKey`).
* **Available Fields**:
  - `dotNumber`, `mcNumber`
  - `legalName`, `dbaName`
  - `allowedToOperate` (`"Y"` / `"N"`)
  - `operatingStatus` (`"AUTHORIZED"`, `"NOT_AUTHORIZED"`, `"INACTIVE"`, `"REVOKED"`)
  - `carrierOperation` (`"BROKER"`, `"CARRIER"`, `"FREIGHT_FORWARDER"`)
  - `safetyRating` (`"SATISFACTORY"`, `"CONDITIONAL"`, `"UNSATISFACTORY"`, `"NONE"`)
  - Out of service inspection data and crash records
  - Physical & mailing addresses, telephone contact numbers
* **Rate Limits**: 10 queries/second burst, 10,000 queries/day per registered key.
* **Terms of Use & Caching**: Public government record under U.S. Freedom of Information Act (FOIA). Caching permitted for performance; cache TTL must not exceed 24 hours for active dispatching, and background stale-while-revalidate must re-verify brokers on active loads.

### 2. Secondary / Fallback: FMCSA Licensing and Insurance (L&I) Public Portal
* **Official URL**: `https://li-public.fmcsa.dot.gov/`
* **Authority**: FMCSA Commercial Information Services.
* **Access Model**: Automated daily batch snapshot / public HTML lookup.
* **Available Fields**: Form BMC-84/85 filing status, policy number, underwriter corporate name, effective date, cancellation/revocation notices.
* **Usage**: Used to cross-check surety bond continuity when QCMobile reports missing or ambiguous bond data.

### 3. Open Government Portal (data.gov)
* **Official URL**: `https://data.transportation.gov/`
* **Access Model**: Monthly bulk open dataset.
* **Usage**: Offline historical analysis and seed lookup, not used for real-time dispatch decisions due to 30-day publication lag.

## Decision Outcome

Chosen: **Primary QCMobile API with L&I verification and offline fixture playback.**

### Core Invariants:
1. **Never Assume Green**: If a lookup fails, times out, or the broker is not found, status is strictly `not_found` or `unknown`. Defaulting to "Authorized" is architecturally prohibited.
2. **Provenance Tracking**: Every verification response records:
   - `source`: `"fmcsa_qcmobile"`, `"fmcsa_li"`, or `"cached"`
   - `endpoint`: Full requested URI
   - `retrieved_at`: UTC timestamp
   - `raw_ref`: SHA-256 hash of the raw response payload
3. **Fail Closed**: In production environments (`ENVIRONMENT=production`), a missing or empty `FMCSA_API_KEY` prevents startup.
