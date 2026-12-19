# FocusPulse — Platform Policy & Hard Safety Rules

## Meta Ads & Google UAC Policy Rules
1. **No Medical or Diagnostic Claims:** Never claim FocusPulse treats, cures, diagnoses, or manages ADHD, anxiety, depression, or any medical condition.
2. **No Personal Attribute Callouts (Meta Policy):** Never address the viewer with asserted sensitive attributes (e.g., "Do you have ADHD?", "Struggling with mental illness?", "Can't stop scrolling because you're addicted?"). Frame behaviors universally ("Ever unlock your phone during a task and forget why?").
3. **No Guaranteed Outcomes:** Do not guarantee exam scores, GPA increases, promotions, or specific income gains.
4. **No Fake OS UI or Deceptive Notifications:** Do not render misleading system-alert popups, fake low-battery warnings, or fake unread-message badges to trick taps.
5. **Offer Transparency:** Whenever referencing the 7-day free trial, avoid hiding that it converts to a paid subscription (`$9.99/mo` or `$59.99/yr`).
6. **No Unsubstantiated Superlatives:** Avoid claims like "#1 app in the world" or fabricated statistics/reviews not grounded in verified fixtures.

## Hard Technical & Spend Guardrails (Enforced in Python)
- **Google UAC Headline Limit:** `<= 30` characters per headline (`2`–`5` headlines per asset group).
- **Google UAC Description Limit:** `<= 90` characters per description (`1`–`5` descriptions per asset group).
- **Google UAC Immutable Fields:** `advertising_channel_type="MULTI_CHANNEL"`, `advertising_channel_sub_type="APP_CAMPAIGN"`, `explicitly_shared_budget=False`, explicit `app_id`, and `contains_eu_political_advertising="DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING"`.
- **Mandatory Staged Status:** Every staged campaign, ad set, and ad must have `status="PAUSED"`.
- **Daily Budget Ceiling:** `daily_budget_usd <= MAX_DAILY_BUDGET_USD` (default `$50.00`).
- **24-Hour Budget Delta Limit:** Never scale an active campaign budget by more than `20%` within 24 hours.
- **Human Approval Required:** Publisher must reject any payload missing a valid `human_approval_token`.
