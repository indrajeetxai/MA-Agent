# End-to-End Mobile App Paid Marketing Agent System — Master Plan

> **Legend:** Items tagged `[ASSUMED]` are sensible architectural defaults chosen during the pre-build audit. Confirm or adjust them before the checkpoint that depends on them.

---

## 1. Architecture Summary

* **Target Vertical & Channels:** Mobile App User Acquisition — **Meta Ads** (Reels/Feed UGC + static) and **Google UAC** (App Campaigns across iOS & Android).
* **Execution Model:** Local-first plain-text operating system (`brain/`, `briefs/`, `skills/`, `evals/`) with typed Pydantic JSON artifacts saved per run in `outputs/runs/<run_id>/`.
* **Data Strategy:** Start with committed synthetic fixtures (`data/fixtures/`) and Meta Ad Library / App Store review exports; swap to live read-only & sandbox APIs only in `CP-12`.
* **Framework Progression:**
  1. `CP-01`–`CP-06`, `CP-08`–`CP-09`: Framework-agnostic standalone Python sub-agents with CLI runners and isolated evals.
  2. `CP-07`: **CrewAI** sequential creative pod (`Research -> Writer <-> Critic`).
  3. `CP-10`–`CP-11`: **LangGraph** `StateGraph` end-to-end orchestrator with `SqliteSaver` checkpoints, bounded retries, and two durable `interrupt()` Human-in-the-Loop (HITL) approval gates.
* **Tech Stack `[ASSUMED]`:** Python 3.12+, `uv`, `pydantic>=2.0`, `pydantic-settings`, `litellm`, `tenacity`, `pandas`, `playwright` (for HTML-to-PNG static ads), `ruff`, `pytest`.
* **Default Models `[ASSUMED]`:** Execution agents via `LLM_MODEL_DEFAULT=gpt-4o-mini` (or equivalent); independent Critic LLM-as-a-Judge via `LLM_MODEL_CRITIC=claude-3-5-sonnet-latest` (different model family to reduce shared blind spots); `LLM_MODE=mock` default for $0 deterministic testing.
* **Seed App Context `[ASSUMED]`:** Placeholder consumer subscription app **`FocusPulse`** (iOS & Android Pomodoro + distraction-blocker app; target CPI $2.50 Android / $4.00 iOS; target D7 ROAS >= 35%; monthly subscription $9.99 / annual $59.99).
* **RAG Policy:** Intentionally excluded in `CP-01`–`CP-11` (all app memory fits comfortably in plain Markdown under `brain/`). Optional local vector retrieval is isolated to `CP-12`.

### End-to-End Dataflow
```text
[brain/ + data/fixtures/]
   ├──► (02) Analyst (Deterministic Metrics + LLM) ──► updates brain/learnings.md
   └──► (01) Research (Competitors + App Reviews)  ──► ResearchPack JSON
                 │
                 ▼
        (03) Writer (Meta UGC + Google UAC Bundles + Hypothesis IDs)
                 │
                 ▼
        (04) Critic (Deterministic Spec/Policy + LLM Judge vs taste.md)
                 │  ▲
                 │  └── FAIL (max 3 bounded revisions)
                 ▼ PASS
      [HITL Gate #1: Human approves creative briefs/scripts]
                 │
                 ▼
        (05) Media (Playwright 9:16/1:1/16:9 Statics + UGC Storyboards)
                 │
                 ▼
      [HITL Gate #2: Human approves final assets & budget cap]
                 │
                 ▼
        (06) Publisher (Strict Schema Validator -> PAUSED Mock/Sandbox Stager)
                 │
                 └──► Future performance feeds back into (02) Analyst
```

---

## 2. Exact Folder Tree

```text
.
├── AGENTS.md
├── START_HERE.md
├── .env.example
├── .gitignore
├── pyproject.toml
├── .agents/
│   └── skills/
│       └── build-next-checkpoint/
│           └── SKILL.md
├── brain/
│   ├── app.md
│   ├── icp.md
│   ├── taste.md
│   ├── policy_rules.md
│   ├── visual_style.md
│   └── learnings.md
├── briefs/
│   └── weekly_ua_sprint.md
├── skills/
│   ├── competitor_teardown.md
│   ├── ua_diagnostics.md
│   ├── uac_asset_copy.md
│   ├── meta_ugc_scripts.md
│   ├── mobile_creative_specs.md
│   └── campaign_naming_and_guardrails.md
├── prompts/
│   ├── 01_research_agent.md
│   ├── 02_analyst_agent.md
│   ├── 03_writer_agent.md
│   ├── 04_critic_agent.md
│   ├── 05_media_agent.md
│   └── 06_publisher_agent.md
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── logging.py
│   │   ├── llm.py
│   │   └── storage.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── research.py
│   │   ├── analytics.py
│   │   ├── creative.py
│   │   ├── critic.py
│   │   ├── media.py
│   │   └── publisher.py
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── research/
│   │   ├── analyst/
│   │   ├── writer/
│   │   ├── critic/
│   │   ├── media/
│   │   │   └── templates/
│   │   └── publisher/
│   └── orchestration/
│       ├── __init__.py
│       ├── crewai_pod.py
│       └── langgraph_pipeline.py
├── evals/
│   ├── research_eval.py
│   ├── analyst_eval.py
│   ├── writer_eval.py
│   ├── critic_eval.py
│   ├── media_eval.py
│   ├── publisher_eval.py
│   └── e2e_eval.py
├── tests/
├── data/
│   ├── fixtures/
│   └── local/
├── outputs/
├── logs/
└── docs/
    ├── plan.md
    ├── build-log.md
    ├── learnings.md
    └── first-session-prompt.md
```

---

## 3. Sub-Agent Specifications & Contracts

### Sub-Agent #1: Research Agent (`src/agents/research/`)
* **Single Responsibility:** Distill raw competitor ad snapshots and App Store reviews into structured, evidence-backed creative angles and hook patterns.
* **Inputs:** `ResearchInput` (paths to `brain/app.md`, `brain/icp.md`, `skills/competitor_teardown.md`, competitor ads JSON, app reviews JSON, optional brief).
* **Outputs:** `ResearchPack` JSON (`run_id`, `competitor_hooks[]` with mandatory `source_id`, `user_pain_points[]`, `ranked_angles[]`, `summary_markdown`).
* **Tools / APIs:** Local JSON/CSV fixture reader (`CP-03`); optional Meta Ad Library `ads_archive` client (`CP-12`).
* **Eval Criteria:** 100% of cited `source_id` values exist in input fixtures (zero hallucinated ads/reviews); valid Pydantic schema; every angle specifies `{hook_type, format, target_pain, cta}`.

### Sub-Agent #2: Analyst Agent (`src/agents/analyst/`)
* **Single Responsibility:** Compute exact paid UA KPIs deterministically in Python, diagnose anomalies/fatigue via LLM, and append verified rules to `brain/learnings.md`.
* **Inputs:** `AnalyticsInput` (campaign performance CSV with Meta & UAC rows across iOS/Android, `brain/app.md` KPI targets, `skills/ua_diagnostics.md`).
* **Outputs:** `AnalyticsReport` JSON (`computed_metrics`, `anomalies[]`, `fatigued_creatives[]`, `recommended_actions[]`, `proposed_learnings[]`) + Markdown report + idempotent update to `brain/learnings.md`.
* **Tools / APIs:** Deterministic `pandas` metrics engine (`metrics_engine.py`); optional Meta/Google Ads read-only connectors (`CP-12`).
* **Eval Criteria:** Detects 3/3 seeded synthetic anomalies (iOS SKAN low-volume <40 installs/day, >40% hook-rate drop, >20% 24h budget shock); 0 numerical discrepancies between LLM prose and `metrics_engine.py`.

### Sub-Agent #3: Writer Agent (`src/agents/writer/`)
* **Single Responsibility:** Produce testable, platform-compliant Meta UGC ad scripts and Google UAC asset groups grounded in Research + `brain/learnings.md`.
* **Inputs:** `WriterInput` (`ResearchPack`, `brain/app.md`, `brain/icp.md`, `brain/taste.md`, `brain/learnings.md`, `skills/uac_asset_copy.md`, `skills/meta_ugc_scripts.md`, optional `CriticReview` revision notes).
* **Outputs:** `CampaignCopyPack` JSON (`hypothesis_id`, `naming_slug`, `meta_ugc_ads[]` with 3s visual hook + 30s script + primary text + headline, `uac_asset_groups[]` with 2–5 headlines <=30 chars and 1–5 descriptions <=90 chars).
* **Tools / APIs:** `src/core/llm.py` structured output generation.
* **Eval Criteria:** 100% of UAC headlines <=30 chars and descriptions <=90 chars; valid `hypothesis_id` naming convention; 0 banned clichés from `brain/taste.md`; supports targeted revision mode when `CriticReview` is passed.

### Sub-Agent #4: Critic Agent (`src/agents/critic/`)
* **Single Responsibility:** Gatekeep every creative pack via deterministic policy/spec validation plus an independent LLM-as-a-Judge brand-taste review.
* **Inputs:** `CriticInput` (`CampaignCopyPack`, `brain/taste.md`, `brain/policy_rules.md`).
* **Outputs:** `CriticReview` JSON (`status: "PASS" | "FAIL"`, `deterministic_errors[]`, `taste_checks[]` as binary PASS/FAIL items, `revision_instructions`).
* **Tools / APIs:** Pure Python spec/policy validator (`rules_checker.py`) + independent LLM judge call (`LLM_MODEL_CRITIC`).
* **Eval Criteria:** Tested on a golden benchmark of 10 intentionally defective ads + 5 proven strong ads; must reject >=9/10 bad ads and approve >=4/5 good ads.

### Sub-Agent #5: Media Agent (`src/agents/media/`)
* **Single Responsibility:** Convert `PASS`-rated copy packs into spec-compliant static ad images (9:16, 1:1, 16:9) and structured UGC shot-by-shot video storyboards.
* **Inputs:** `MediaInput` (approved `CampaignCopyPack`, `brain/visual_style.md`, `skills/mobile_creative_specs.md`).
* **Outputs:** `MediaManifest` JSON (`assets[]` with file path, aspect ratio, pixel dimensions, file size bytes, platform target, storyboard JSON, total API cost USD) + rendered PNG files.
* **Tools / APIs:** Local HTML/CSS + headless `playwright` renderer (default $0); optional image/TTS API hooks behind `MAX_MEDIA_COST_USD` cap `[ASSUMED]`.
* **Eval Criteria:** Pillow verifies exact pixel dimensions (`1080x1920`, `1080x1080`, `1200x628`), non-empty files, safe-zone compliance metadata, and total cost <= cap.

### Sub-Agent #6: Publisher Agent (`src/agents/publisher/`)
* **Single Responsibility:** Compile approved creative packs and media manifests into strictly validated Meta Marketing API and Google UAC `PAUSED` draft payloads.
* **Inputs:** `PublisherInput` (`CampaignCopyPack`, `MediaManifest`, `human_approval_token`, `skills/campaign_naming_and_guardrails.md`).
* **Outputs:** `StagedCampaignReceipt` JSON (`publish_mode`, `meta_payload`, `uac_payload`, `validation_passed`, `staged_ids`, `audit_timestamp`).
* **Tools / APIs:** Local mock API validator (`CP-09`); Google Ads Test Manager & Meta Sandbox adapters (`CP-12`).
* **Eval Criteria:** Hard-fails if `human_approval_token` is missing, if any entity has `status != "PAUSED"`, if UAC payload omits `MULTI_CHANNEL` / `APP_CAMPAIGN` / non-shared budget / `app_id` / EU political ad flag, or if daily budget exceeds `MAX_DAILY_BUDGET_USD`.

### Sub-Agent #7: Orchestrator (`src/orchestration/`)
* **Single Responsibility:** Coordinate multi-agent execution, bounded retries, state persistence, and durable HITL approvals without embedding domain business logic.
* **Inputs:** Weekly brief path + run configuration.
* **Outputs:** Persisted SQLite graph state (`data/local/orchestrator.db`), full run folder `outputs/runs/<run_id>/`, structured JSONL audit log.
* **Tools / APIs:** CrewAI (`CP-07` creative pod) and LangGraph `StateGraph` + `SqliteSaver` + `interrupt()` (`CP-10`).
* **Eval Criteria:** Fault-injection suite proves clean timeout retry, hard cap at 3 Critic->Writer revisions, state resume after `interrupt()`, and zero Publisher calls when human rejects.

---

## 4. Ordered Checkpoint Roadmap

### [x] CP-01: Repo Bootstrap, Settings, Structured Logging & Core LLM Wrapper
* **Dependencies:** None (requires starter scaffold committed).
* **API Keys Needed:** None (`LLM_MODE=mock`).
* **Goal / Scope:** Initialize the Python 3.12+ `uv` project, typed settings (`pydantic-settings`), JSONL run logger, run storage helper, and `litellm` wrapper with `tenacity` retries, token/cost tracking, and deterministic `LLM_MODE=mock` support.
* **Files to Create / Update:**
  * `pyproject.toml`
  * `src/__init__.py`
  * `src/core/__init__.py`
  * `src/core/config.py`
  * `src/core/logging.py`
  * `src/core/storage.py`
  * `src/core/llm.py`
  * `tests/test_core.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv sync` succeeds cleanly.
  * `uv run ruff check .` and `uv run ruff format --check .` pass with zero errors.
  * `uv run pytest tests/test_core.py -q` passes: verifies config defaults (`PUBLISH_MODE=mock`, `LLM_MODE=mock`, `MAX_DAILY_BUDGET_USD=50.0`), mock structured JSON completion, retry behavior on simulated transient error, cost-cap enforcement, and JSONL log emission under `logs/`.

### [x] CP-02: Plain-Text Brain OS, Fixtures & Shared Pydantic Contracts
* **Dependencies:** `CP-01`
* **API Keys Needed:** None.
* **Goal / Scope:** Create the `brain/` plain-text memory files for the seed mobile app (`FocusPulse` `[ASSUMED]`), domain `skills/` playbooks, sample brief, committed synthetic fixtures (competitor ads, App Store reviews, 30-day Meta + UAC campaign CSV with 3 seeded anomalies), and all shared Pydantic v2 schemas in `src/schemas/`.
* **Files to Create / Update:**
  * `brain/app.md`, `brain/icp.md`, `brain/taste.md`, `brain/policy_rules.md`, `brain/visual_style.md`, `brain/learnings.md`
  * `briefs/weekly_ua_sprint.md`
  * `skills/competitor_teardown.md`, `skills/ua_diagnostics.md`, `skills/uac_asset_copy.md`, `skills/meta_ugc_scripts.md`, `skills/mobile_creative_specs.md`, `skills/campaign_naming_and_guardrails.md`
  * `data/fixtures/competitor_ads.json`, `data/fixtures/app_reviews.json`, `data/fixtures/mock_campaigns.csv`
  * `src/schemas/__init__.py`, `src/schemas/common.py`, `src/schemas/research.py`, `src/schemas/analytics.py`, `src/schemas/creative.py`, `src/schemas/critic.py`, `src/schemas/media.py`, `src/schemas/publisher.py`
  * `tests/test_schemas.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run pytest tests/test_schemas.py -q` validates round-trip serialization for all 6 agent schema modules and enforces negative tests (e.g., UAC headline >30 chars raises `ValidationError`, Publisher `status="ENABLED"` raises `ValidationError`).
  * Fixtures load cleanly and `mock_campaigns.csv` contains both Meta and Google UAC rows across iOS and Android with 3 verifiable anomalies.

### [x] CP-03: Sub-Agent #1 — Research Agent (Standalone CLI + Eval)
* **Dependencies:** `CP-02`
* **API Keys Needed:** None in `LLM_MODE=mock` (optional LLM key only if running live smoke test).
* **Goal / Scope:** Build standalone `01_research_agent` reading `prompts/01_research_agent.md`, `brain/`, `skills/competitor_teardown.md`, and `data/fixtures/` to output a validated `ResearchPack` JSON and Markdown brief into `outputs/runs/<run_id>/`.
* **Files to Create / Update:**
  * `src/agents/__init__.py`
  * `src/agents/research/__init__.py`
  * `src/agents/research/agent.py`
  * `src/agents/research/run.py`
  * `evals/research_eval.py`
  * `tests/test_research_agent.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run python -m src.agents.research.run --brief briefs/weekly_ua_sprint.md` exits 0 in `LLM_MODE=mock` and writes `research_pack.json` + `research_brief.md` under `outputs/runs/<run_id>/`.
  * `uv run pytest tests/test_research_agent.py evals/research_eval.py -q` passes: confirms 100% `source_id` grounding against input fixtures and zero hallucinated IDs.

### [x] CP-04: Sub-Agent #2 — Analyst Agent (Deterministic Metrics + LLM + Memory Write-Back)
* **Dependencies:** `CP-03`
* **API Keys Needed:** None in `LLM_MODE=mock`.
* **Goal / Scope:** Build `metrics_engine.py` (pure deterministic `pandas` computation of CPI, CPA, D7 ROAS, hook-rate delta, 24h budget shock, SKAN install threshold) paired with `02_analyst_agent` LLM diagnostics and safe, idempotent append to `brain/learnings.md`.
* **Files to Create / Update:**
  * `prompts/02_analyst_agent.md`
  * `src/agents/analyst/__init__.py`
  * `src/agents/analyst/metrics_engine.py`
  * `src/agents/analyst/agent.py`
  * `src/agents/analyst/run.py`
  * `evals/analyst_eval.py`
  * `tests/test_analyst_agent.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run python -m src.agents.analyst.run --csv data/fixtures/mock_campaigns.csv --dry-run-memory` exits 0 and writes `analytics_report.json` + `analytics_report.md`.
  * `uv run pytest tests/test_analyst_agent.py evals/analyst_eval.py -q` passes: detects 3/3 seeded anomalies, proves 0 arithmetic drift vs. `metrics_engine.py`, and verifies duplicate learnings are not re-appended.

### [ ] CP-05: Sub-Agent #3 — Writer Agent (Meta UGC + Google UAC Bundles + Revision Mode)
* **Dependencies:** `CP-04`
* **API Keys Needed:** None in `LLM_MODE=mock`.
* **Goal / Scope:** Build standalone `03_writer_agent` consuming a `ResearchPack` + `brain/learnings.md` + `brain/taste.md` to generate structured Meta UGC scripts and Google UAC asset bundles tagged with `hypothesis_id`, plus support for surgical revisions when given a `CriticReview`.
* **Files to Create / Update:**
  * `prompts/03_writer_agent.md`
  * `src/agents/writer/__init__.py`
  * `src/agents/writer/agent.py`
  * `src/agents/writer/run.py`
  * `evals/writer_eval.py`
  * `tests/test_writer_agent.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run python -m src.agents.writer.run --research <sample_research_pack.json>` exits 0 and outputs a valid `CampaignCopyPack`.
  * `uv run pytest tests/test_writer_agent.py evals/writer_eval.py -q` passes: asserts all UAC headlines <=30 chars, descriptions <=90 chars, valid naming slug + `hypothesis_id`, zero banned clichés, and working revision mode.

### [ ] CP-06: Sub-Agent #4 — Critic Agent (Deterministic Validator + Independent LLM Judge)
* **Dependencies:** `CP-05`
* **API Keys Needed:** None in `LLM_MODE=mock` (optional second LLM key when running live Critic judge).
* **Goal / Scope:** Build standalone `04_critic_agent` combining pure-Python spec/policy checks (`rules_checker.py`) with an independent LLM-as-a-Judge pass (`LLM_MODEL_CRITIC`) grading binary PASS/FAIL taste checks against `brain/taste.md` and `brain/policy_rules.md`.
* **Files to Create / Update:**
  * `prompts/04_critic_agent.md`
  * `src/agents/critic/__init__.py`
  * `src/agents/critic/rules_checker.py`
  * `src/agents/critic/agent.py`
  * `src/agents/critic/run.py`
  * `data/fixtures/critic_golden_set.json` (10 bad ads + 5 good ads)
  * `evals/critic_eval.py`
  * `tests/test_critic_agent.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run pytest tests/test_critic_agent.py evals/critic_eval.py -q` passes: catches >=9/10 intentionally bad ads and approves >=4/5 good ads on the golden benchmark.

### [ ] CP-07: CrewAI Creative Pod (Orchestration Stage 1)
* **Dependencies:** `CP-06`
* **API Keys Needed:** None in `LLM_MODE=mock`.
* **Goal / Scope:** Wire standalone `Research -> Writer <-> Critic` into a clean CrewAI `Crew` with a bounded revision cap (`max_revisions=3`) while reusing the exact Pydantic schemas and core logic from `src/agents/` (zero business logic duplication).
* **Files to Create / Update:**
  * `pyproject.toml` (add `crewai`)
  * `src/orchestration/__init__.py`
  * `src/orchestration/crewai_pod.py`
  * `tests/test_crewai_pod.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run python -m src.orchestration.crewai_pod --brief briefs/weekly_ua_sprint.md` completes end-to-end in mock mode and persists `research_pack.json`, `copy_pack.json`, and `critic_review.json`.
  * `uv run pytest tests/test_crewai_pod.py -q` verifies bounded revision stop behavior (escalates cleanly after 3 forced Critic failures).

### [ ] CP-08: Sub-Agent #5 — Media Agent (Playwright Static Renderer + UGC Storyboards)
* **Dependencies:** `CP-06`
* **API Keys Needed:** None by default (`ENABLE_PAID_MEDIA_APIS=false`; only ask for `FAL_KEY` / `ELEVENLABS_API_KEY` if user explicitly enables paid media APIs).
* **Goal / Scope:** Build standalone `05_media_agent` turning a `PASS`-rated `CampaignCopyPack` into crisp 9:16, 1:1, and 16:9 static ad PNGs via HTML/CSS + headless Playwright (zero API cost) plus shot-by-shot UGC video storyboards, with an optional behind-flag hook for paid image/TTS APIs capped by `MAX_MEDIA_COST_USD`.
* **Files to Create / Update:**
  * `prompts/05_media_agent.md`
  * `src/agents/media/__init__.py`
  * `src/agents/media/templates/` (HTML/CSS templates for 9:16, 1:1, 16:9)
  * `src/agents/media/renderer.py`
  * `src/agents/media/agent.py`
  * `src/agents/media/run.py`
  * `evals/media_eval.py`
  * `tests/test_media_agent.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run python -m src.agents.media.run --copy-pack <sample_copy_pack.json>` generates PNGs + `media_manifest.json` under `outputs/runs/<run_id>/media/`.
  * `uv run pytest tests/test_media_agent.py evals/media_eval.py -q` passes: Pillow verifies exact pixel dimensions (`1080x1920`, `1080x1080`, `1200x628`), non-empty assets, storyboard structure, and cost cap compliance.

### [ ] CP-09: Sub-Agent #6 — Publisher Agent (Strict Meta & Google UAC `PAUSED` Stager)
* **Dependencies:** `CP-08`
* **API Keys Needed:** None (`PUBLISH_MODE=mock`).
* **Goal / Scope:** Build standalone `06_publisher_agent` validating and staging Meta Marketing API and Google Ads UAC payloads strictly in `PAUSED` mode against a local mock API validator, enforcing human approval token presence, naming conventions, UAC immutable fields, and budget caps.
* **Files to Create / Update:**
  * `prompts/06_publisher_agent.md`
  * `src/agents/publisher/__init__.py`
  * `src/agents/publisher/validators.py`
  * `src/agents/publisher/mock_server.py`
  * `src/agents/publisher/agent.py`
  * `src/agents/publisher/run.py`
  * `evals/publisher_eval.py`
  * `tests/test_publisher_agent.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run pytest tests/test_publisher_agent.py evals/publisher_eval.py -q` passes: valid approved bundle stages `PAUSED` Meta + UAC payloads cleanly; missing approval token, `status="ENABLED"`, >20% budget delta, or budget > `MAX_DAILY_BUDGET_USD` all raise hard validation errors.

### [ ] CP-10: Sub-Agent #7 — LangGraph End-to-End Orchestrator with Dual HITL Interrupts
* **Dependencies:** `CP-07`, `CP-09`
* **API Keys Needed:** None in `LLM_MODE=mock`.
* **Goal / Scope:** Wrap all 6 sub-agents in a LangGraph `StateGraph` backed by `SqliteSaver` (`data/local/orchestrator.db`) with explicit typed `PipelineState`, bounded Critic<->Writer cycles, and two durable `interrupt()` human approval gates (Gate #1 after Critic PASS; Gate #2 before Publisher).
* **Files to Create / Update:**
  * `pyproject.toml` (add `langgraph`, `langgraph-checkpoint-sqlite`)
  * `src/orchestration/langgraph_pipeline.py`
  * `src/orchestration/cli.py` (commands: `start`, `status`, `approve`, `reject`)
  * `tests/test_langgraph_pipeline.py`
* **Verification / Acceptance Check ("Done When..."):**
  * CLI `start` runs Analyst + Research + Writer/Critic and pauses cleanly at Gate #1 with a persisted `thread_id`.
  * CLI `approve` resumes into Media and pauses at Gate #2; second `approve` runs Publisher and completes.
  * `uv run pytest tests/test_langgraph_pipeline.py -q` verifies pause/resume durability across separate process calls and confirms `reject` halts without calling Publisher.

### [ ] CP-11: End-to-End Simulation, Fault-Injection Evals & Closed Feedback Loop
* **Dependencies:** `CP-10`
* **API Keys Needed:** None in `LLM_MODE=mock`.
* **Goal / Scope:** Build an automated end-to-end simulation and fault-injection test suite exercising the full closed loop across 2 simulated weekly cycles (Cycle 1 produces staged campaigns -> Cycle 2 Analyst ingests updated CSV -> updates `brain/learnings.md` -> Cycle 2 Writer references the new learning) plus resilience checks.
* **Files to Create / Update:**
  * `evals/e2e_eval.py`
  * `tests/test_e2e_resilience.py`
  * `data/fixtures/mock_campaigns_week2.csv`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run pytest evals/e2e_eval.py tests/test_e2e_resilience.py -q` passes: verifies 2-cycle learning propagation, simulated transient LLM timeout recovery, Critic max-retry escalation, HITL rejection safety, and complete JSONL audit log integrity.

### [ ] CP-12: Live-API Adapter Readiness & Optional Local RAG Memory Layer
* **Dependencies:** `CP-11`
* **API Keys Needed:** Optional (Meta/Google sandbox credentials only if running live smoke tests; mocked unit tests pass without keys).
* **Goal / Scope:** Add swappable read-only Meta (`ads_read`) / Meta Ad Library (`ads_archive`) and Google Ads reporting + sandbox `PAUSED` adapters behind feature flags, PLUS an optional local semantic memory module (`src/core/rag.py`, disabled by default until corpus >100 historical ads/reviews) so you can scale cleanly when live data arrives.
* **Files to Create / Update:**
  * `src/agents/research/meta_ad_library_client.py`
  * `src/agents/analyst/live_connectors.py`
  * `src/agents/publisher/sandbox_clients.py`
  * `src/core/rag.py`
  * `tests/test_live_adapters_and_rag.py`
* **Verification / Acceptance Check ("Done When..."):**
  * `uv run pytest tests/test_live_adapters_and_rag.py -q` passes with HTTP mocking (and optional live smoke test skipped gracefully when credentials are absent).
  * `ENABLE_RAG=false` keeps plain-text `brain/` behavior untouched; `ENABLE_RAG=true` indexes and retrieves top-k historical hooks/reviews accurately in tests.
