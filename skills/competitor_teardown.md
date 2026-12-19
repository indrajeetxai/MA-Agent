# Skill Playbook — Competitor Teardown & Review Mining

## Hook Taxonomy
Classify every competitor ad into exactly one primary hook type:
- **`problem_agitation`**: Calls out a specific relatable distraction moment or frustration right away.
- **`social_proof`**: Leads with credible user counts, ratings, or authentic peer reaction (only cite verified source data).
- **`contrarian`**: Challenges a popular productivity myth (e.g., "Stop trying harder willpower—add a 3-second pause").
- **`demo_first`**: Opens immediately on the app interface executing its core action in 0–3 seconds.
- **`offer_led`**: Leads cleanly with the transparent 7-day trial or pricing contrast.
- **`identity_callout`**: Anchors on a role/moment ("When you're 40 minutes into debugging and check one text...").

## Longevity Bias Heuristic
- Ads running **`>= 30 days`** (`days_active >= 30`) are stronger proxies for profitable, sustained spend. Weight them higher than `< 14 day` tests when ranking creative angles.

## Strict Evidence Grounding
- Every extracted hook, pain point, and ranked angle **must** cite one or more exact `source_id` strings from the input JSON fixtures.
- Never invent an ad, review quote, rating, metric, or `source_id`.
- Output minimum **3**, maximum **5** ranked angles ordered from highest expected CPI impact (`rank: 1`) downward.
