# Skill Playbook — Paid UA Diagnostics & Anomaly Thresholds

## Exact KPI Formulas (Compute Deterministically in Python)
- **`CPI`** (Cost Per Install) = `spend_usd / installs` (`0.0` if `installs == 0`)
- **`CPA / Cost per Trial`** = `spend_usd / trials` (`0.0` if `trials == 0`)
- **`D7 ROAS`** = `d7_revenue_usd / spend_usd` (ratio; `0.35` = `35%`; `0.0` if `spend_usd == 0`)
- **`3s Hook Rate`** = `video_3s_views / impressions` (`0.0` if `impressions == 0`)
- **`CTR`** (Click-Through Rate) = `clicks / impressions` (`0.0` if `impressions == 0`)
- **`CVR`** (Click-to-Install) = `installs / clicks` (`0.0` if `clicks == 0`)

## Mandatory Anomaly Detection Rules
1. **`ios_skan_low_volume` (`high` severity):**
   - Trigger when `os == "ios"` and average daily `installs` over the recent 7-day window is strictly **`< 40.0` installs/day**.
   - Action: Consolidate fragmented iOS ad sets/campaigns or raise budget cautiously to regain SKAN privacy-threshold signal.
2. **`creative_hook_fatigue` (`high` severity):**
   - Trigger when recent 7-day `3s Hook Rate` drops strictly **`> 40%`** relative to the campaign's baseline (first 15 days or prior window): `(baseline_hook - recent_hook) / baseline_hook > 0.40`.
   - Action: Refresh the first 0–3s visual/spoken hook immediately while preserving the proven offer/CTA.
3. **`budget_shock_24h` (`medium` / `high` severity):**
   - Trigger when day-over-day `daily_budget_usd` changes strictly **`> 20%`** (`abs(budget_t - budget_t_minus_1) / budget_t_minus_1 > 0.20`).
   - Action: Freeze further scaling for 72 hours until CPI stabilizes; document the `<= 20%`/24h rule in `brain/learnings.md`.

## Reporting Discipline
- All arithmetic comes strictly from `metrics_engine.py`. The LLM interpreter must never recalculate or round-drift metrics away from the deterministic payload.
