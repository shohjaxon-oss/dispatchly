# ADR-0010: Market Rate Intelligence and Tenant Lane Analytics

## Status
Accepted

## Context
Commercial freight dispatchers rely on lane rate intelligence to evaluate broker load offers and negotiate competitive spot rates.
Prior to Step 06, the frontend (`MarketIntelView.tsx`) displayed hardcoded mock markets with fabricated rate ranges (e.g., Midwest to Southeast $2.85–$3.10) and static trends. This violated `docs/GLOBAL_RULES.md` and created severe financial risk by presenting synthetic market figures as actionable rate benchmarks.

## Evaluated Alternatives

### 1. DAT iQ / DAT RateView API
- **Pros**: The North American trucking industry standard; incorporates hundreds of millions of actual rate confirmations.
- **Cons**: Requires prohibitive enterprise licensing contracts ($1,500+ / month / seat minimum), strict NDA, explicit contractual restrictions against multi-tenant redistribution, and onerous credential audits.
- **Feasibility**: Not accessible for self-hosted or standard open-source deployments.

### 2. Truckstop Rate Insights / Greenscreens.ai
- **Pros**: Machine-learning driven spot rate predictions and broker-to-carrier spread analysis.
- **Cons**: High commercial API costs, restrictive vendor contracts, and dependency on third-party availability.

### 3. Tenant Historical Dispatch Analytics (Selected Strategy)
- **Architecture**: Derive real rate distributions (min, max, median, 25th percentile, 75th percentile, average RPM) strictly from the tenant's own historical loads stored in the operational database (`loads` table with status in `assigned`, `in_transit`, `delivered`).
- **Privacy & Isolation**: Absolute multi-tenant isolation. No pooling or cross-tenant data leakage without explicit contractual data consortium consent.
- **Statistical Rigor & Guardrails**:
  - Minimum sample size threshold: **$N \ge 3$** observations within a lookback window (default 90 days).
  - If $N < 3$, the system explicitly returns `insufficient_data: true` and withholds synthetic percentiles.
  - No synthetic national baseline or mock filler data is ever returned.
  - Every analytics response includes clear provenance: `sample_size`, `lookback_days`, `earliest_date`, `latest_date`, and `source: "tenant_history"`.

## Decision
1. Remove all hardcoded market mock data from the platform.
2. Implement `LaneAnalyticsService` operating exclusively on tenant historical load records.
3. Expose REST endpoints:
   - `GET /v1/analytics/lanes`: Summary list of active lanes with sufficient tenant history.
   - `GET /v1/analytics/lanes/{origin_state}/{dest_state}`: Detailed distribution (p25, p50, p75, RPM) for a specific origin-destination state pair.
   - `GET /v1/analytics/brokers/{broker_id}/rates`: Historical average and recent rates offered by a specific broker to this tenant.
4. If third-party commercial rate providers (DAT / Truckstop) are integrated in future commercial editions, they must be configured via tenant-provided API keys and explicitly disclosed in the response provenance.

## Consequences
- **Positive**: Complies with truth register requirements; zero fabricated data; 100% auditable numbers rooted in actual carrier revenue.
- **Negative**: Newly onboarded carriers or rare lanes will show "Insufficient historical data" until sufficient loads are recorded.
