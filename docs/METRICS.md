# Dispatchly Metrics & Formulas Specification

Every metric displayed in Dispatchly is computed strictly from the tenant's own verified operational records (`organization_id`-scoped). When sample size `n < min_sample_size`, metrics explicitly return `status = "insufficient_data"` and `value = null`.

---

## 1. Broker Scorecard Metrics (Step 08.5)

All broker metrics require a lookback window (`period_days`, default `180`) and report both sample count `n` and `period_days`. There is **no** opaque composite "trust score".

### 1.1 Average & Median Days-to-Pay
Computed over tenant `Invoice` rows where `broker_id = B`, `status = 'paid'`, `paid_at IS NOT NULL`, `issued_at >= now - period_days`:

$$\text{days\_to\_pay}_i = \frac{\text{paid\_at}_i - \text{issued\_at}_i}{86400\text{s}}$$

- `avg_days_to_pay = round(mean(days_to_pay), 2)` if `n >= min_sample_size` else `null`
- `median_days_to_pay = round(median(days_to_pay), 2)` if `n >= min_sample_size` else `null`
- `n_paid_invoices = count(invoices)`

### 1.2 Message Response Time (Minutes)
Computed over tenant `Message` pairs within a thread/sender domain where an outbound message (`direction = 'outbound'`) is followed by the broker's inbound reply (`direction = 'inbound'`):

$$\text{response\_minutes}_k = \frac{\text{reply.received\_at}_k - \text{outbound.created\_at}_k}{60\text{s}}$$

- `avg_response_minutes = round(mean(response_minutes), 1)` if `n >= min_sample_size` else `null`
- `n_response_pairs = count(pairs)`

### 1.3 Cancellation / TONU Rate
Computed over tenant `Load` rows where `broker_id = B`, `deleted_at IS NULL`, `created_at >= now - period_days`:

- `tonu_or_cancelled_count`: count of loads with `status == 'cancelled'` OR at least one `LoadRateItem` with `item_type == 'tonu'`
- `cancel_tonu_share_pct = round(100 * tonu_or_cancelled_count / n_loads, 2)` if `n_loads >= min_sample_size` else `null`

### 1.4 Rate vs. Tenant Lane Median (%)
For each load with `broker_id = B` that has computed `rpm = target_rate / loaded_miles` on an origin-state -> destination-state lane where the tenant has a historical lane median RPM (`lane_median_rpm` from Step 06 analytics, `n_lane >= 3`):

$$\text{delta\_pct}_i = \frac{\text{load\_rpm}_i - \text{lane\_median\_rpm}_i}{\text{lane\_median\_rpm}_i} \times 100$$

- `rate_vs_lane_median_pct = round(mean(delta_pct), 2)` if `n_compared >= min_sample_size` else `null`

### 1.5 Total Loads Together
- `total_loads_together = count(loads for broker B in period)`

---

## 2. Saved Lane Radar Match Logic (Step 08.5)
Evaluated exclusively against the tenant's own ingested loads (`organization_id`-scoped). Never scrapes external load boards.
- `origin_states`: empty list matches any; otherwise pickup stop state must be in `origin_states`.
- `dest_states`: empty list matches any; otherwise final delivery stop state must be in `dest_states`.
- `equipment_types`: empty list matches any; otherwise `load.equipment_type` must match.
- `min_rpm`: if specified, load must have both rate and positive miles so `rpm >= min_rpm`.
- `broker_ids`: empty list matches any; otherwise `load.broker_id` must be in list.
- Each match stores a human-readable `explanation` array detailing every satisfied criterion.
