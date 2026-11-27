# ADR 0009: Commercial Routing Engine and Official EIA Diesel Price Integration

* Status: Accepted
* Date: 2026-11-27
* Deciders: Platform Architecture, Route Engineering, Fleet Financials

## Context and Problem Statement

Freight profitability calculations require two foundational inputs:
1. Exact highway miles between pickup, intermediate stops, and delivery points, plus deadhead miles from the driver's current position.
2. The prevailing regional or national retail on-highway diesel fuel price (\$ per gallon).

The legacy prototype used a hard-coded fuel price of `$3.85/gallon` in `calculator.ts` and estimated miles from client-side approximations.

## Decision Drivers

* **Accuracy**: Miles must reflect real commercial highway routes, not straight-line geodesic estimates.
* **Licensing & Caching**: External map and fuel data providers have strict terms of service regarding caching and storage.
* **Deterministic Fallback**: If an address cannot be resolved or route service is down, distance MUST be returned as `null` ("distance unavailable"), never a fabricated default.
* **EIA Regulatory Price**: Diesel prices must track official United States government weekly retail benchmarks.

## Evaluated Routing & Fuel Options

### 1. Routing Engine Options
* **Option A: Self-hosted Open Source Routing Machine (OSRM) on OpenStreetMap (OSM)**
  - *Licence*: ODbL / BSD 2-Clause.
  - *Caching*: Unlimited local caching and persistent matrix storage.
  - *Truck clearance*: Requires truck-specific OSM profile (height/weight/axle limits).
  - *Cost*: \$0 per query (self-hosted compute only).
* **Option B: Commercial APIs (PC*MILER / Trimble / Google Maps)**
  - *Cost*: \$0.005–\$0.015 per route. Prohibits persistent storage beyond 30 days under Google Terms of Service § 3.2.3.
* **Decision**: **Option A (OSRM/OSM highway graph routing with offline Haversine highway-circuity factor [1.22x] fallback for offline test suites).**

### 2. Official Diesel Fuel Price: U.S. EIA Open Data API
* **Official Authority**: U.S. Energy Information Administration (Department of Energy).
* **Endpoint**: `https://api.eia.gov/v2/petroleum/pri/gnd/data/`
* **Series Key**: `PET.EMD_EPD2D_PTE_NUS_DPG.W` (Weekly U.S. No 2 Diesel Retail Prices).
* **Update Cadence**: Released weekly every Monday at 4:00 PM Eastern Time.
* **Licensing**: Public domain U.S. Government work. Unlimited caching and redistribution permitted.
* **Staleness Threshold**: Fuel records older than 14 days are marked `is_stale=True`, displaying a warning in the dispatcher UI.
* **Fallback**: Tenant manual diesel price override configured under fleet settings.

## Provenance Standard

Every fuel and mileage calculation response returned to the client must declare:
* `fuel_price_usd`: float or null
* `fuel_price_date`: ISO date string of the weekly survey
* `fuel_source`: `"eia_weekly_diesel"` or `"tenant_override"`
* `loaded_miles`: integer or null
* `deadhead_miles`: integer
* `routing_source`: `"osrm_highway"` or `"gazetteer_circuity"`
