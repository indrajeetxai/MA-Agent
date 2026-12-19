# Skill Playbook — Campaign Naming & Publisher Guardrails

## Naming & Attribution Standards
- **Hypothesis ID (`hypothesis_id`):** Must match `^HYP-[A-Z0-9]+(?:-[A-Z0-9]+)*$` (e.g., `HYP-2026W51-SHIELD-01`).
- **Naming Slug (`naming_slug`):** Lowercase snake_case matching `^[a-z0-9]+(?:_[a-z0-9]+)*$` (e.g., `focuspulse_demo_first_shield_v1`).
- **Campaign Name Convention:** `<channel>_<os>_<geo>_<objective>_<naming_slug>` (e.g., `meta_ios_us_inst_focuspulse_demo_first_shield_v1`).

## Non-Negotiable Publisher Safety Locks
1. **Approval Gate:** Never stage a campaign without a valid `human_approval_token` (minimum 8 characters) produced by HITL Gate #2.
2. **PAUSED-Only Staging:** Every Meta campaign, ad set, and ad—and every Google UAC campaign—must be staged strictly with `status="PAUSED"`.
3. **Daily Budget Cap:** `daily_budget_usd` must be strictly `> 0` and `<= MAX_DAILY_BUDGET_USD` (default `$50.00`).
4. **24h Scaling Limit:** Reject any budget change exceeding `20%` over the previous campaign budget.
5. **Google UAC Immutable Fields:**
   - `advertising_channel_type = "MULTI_CHANNEL"`
   - `advertising_channel_sub_type = "APP_CAMPAIGN"`
   - `explicitly_shared_budget = False`
   - `contains_eu_political_advertising = "DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING"`
   - Valid `app_id` and `app_store` (`APPLE_APP_STORE` or `GOOGLE_APP_STORE`)
