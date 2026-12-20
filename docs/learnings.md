# Agentic Engineering Learnings Log

> **Purpose:** After every verified checkpoint, record the core architectural insight, why we chose a design over alternatives, and any gotchas encountered. This log turns the build into durable proof of work and mental models.

---

## Entry Template (Copy for Each Checkpoint)

```markdown
## [YYYY-MM-DD] — CP-XX: <Checkpoint Title>
- **Core Agentic Concept Learned:** <1-2 sentences>
- **Key Design Decisions:**
  - <decision and why>
- **Tradeoffs & Gotchas:**
  - <what could break or what we deliberately deferred>
- **Reusable Takeaway:** <one sharp principle you can apply to future agent systems>
```

---

## [2026-12-19] — CP-00: Pre-Build Architecture Audit
- **Core Agentic Concept Learned:** Separating **deterministic control** (schemas, arithmetic, retries, budget locks) from **probabilistic reasoning** (creative synthesis, qualitative critique) is what makes an agent system safe to scale into paid advertising.
- **Key Design Decisions:**
  - Build standalone framework-agnostic sub-agents with Pydantic contracts before introducing CrewAI (`CP-07`) or LangGraph (`CP-10`) so orchestration remains a thin wiring layer rather than a black box.
  - Keep domain context in plain Markdown (`brain/`) first and defer RAG to `CP-12` until historical creative volume actually exceeds simple prompt context.
- **Tradeoffs & Gotchas:**
  - Google UAC does not allow pausing individual `AdGroupAd` objects and requires immutable app metadata plus non-shared budgets; encoding these constraints in Pydantic validators prevents costly surprises when moving from mock mode to live sandbox.
- **Reusable Takeaway:** Instructions describe desired behavior; typed code, evals, and least-privilege permissions enforce hard limits.

---

## [2026-12-19] — CP-01: Repo Bootstrap, Settings, Structured Logging & Core LLM Wrapper
- **Core Agentic Concept Learned:** Centralizing all LLM calls behind a single typed gateway with mock mode, retries, and a hard cost ceiling ensures every downstream agent inherits safety and observability automatically.
- **Key Design Decisions:**
  - Route mock mode (`LLM_MODE=mock`) through the exact same Pydantic validation, retry loop, and JSONL telemetry path as live calls so offline tests exercise real wrapper behavior at `$0` cost.
  - Check `MAX_RUN_COST_USD` both before and after completion so runaway retry loops or high-cost calls fail fast with `BudgetExceededError`.
  - Keep `RunLogger` append-only JSONL per `run_id` and `RunStorage` isolated under `outputs/runs/<run_id>/` for simple, inspectable local debugging.
- **Tradeoffs & Gotchas:**
  - `litellm` has a noticeable cold-import cost (~10s on first pytest run), which is acceptable for a provider-agnostic gateway but worth keeping in mind for fast unit test feedback.
  - Using `Settings(_env_file=None)` in unit tests isolates default-value assertions from whatever overrides exist in a developer's local `.env`.
- **Reusable Takeaway:** Build the safety, retry, and logging harness once in `src/core/` before writing your first agent so no sub-agent ever calls an LLM SDK directly.

---

## [2026-12-19] — CP-02: Plain-Text Brain OS, Fixtures & Shared Pydantic Contracts
- **Core Agentic Concept Learned:** Treating domain memory as versioned Markdown (`brain/`, `skills/`) and inter-agent handoffs as strict Pydantic v2 contracts (`extra="forbid"`) gives you readable context engineering paired with hard schema-level guardrails.
- **Key Design Decisions:**
  - Encoded non-negotiable platform and spend locks (`status="PAUSED"`, UAC `MULTI_CHANNEL`/`APP_CAMPAIGN`/non-shared budget, 30/90-char limits, exact pixel dimensions, `$50/day` cap) directly in Pydantic validators instead of relying on prompt wording alone.
  - Added a `CriticReview` model validator guaranteeing `PASS` cannot coexist with deterministic errors or failing taste checks, and `FAIL` must always carry actionable `revision_instructions`.
  - Seeded `mock_campaigns.csv` with realistic historical daily budgets (`$110`–`$270/day`) so healthy iOS campaigns stay above the 40 installs/day SKAN privacy threshold while `uac_ios_us_inst_01` cleanly triggers the low-volume anomaly.
- **Tradeoffs & Gotchas:**
  - Because `WriterInput` references `CriticReview` and `CriticInput` references `CampaignCopyPack`, using `TYPE_CHECKING` in `src/schemas/critic.py` plus explicit `model_rebuild()` calls in `src/schemas/__init__.py` prevents circular imports cleanly.
  - Keeping `MAX_DAILY_BUDGET_USD=50.0` strictly on outbound Publisher payloads (not historical reporting fixtures) avoids conflating staging safety ceilings with real-scale campaign analytics.
- **Reusable Takeaway:** Encode every invariant you would hate to catch in production—character limits, immutable API flags, status locks, and verdict consistency—directly into your typed contract layer before writing a single agent prompt.

---

## [2026-12-20] — CP-03: Sub-Agent #1 — Research Agent (Standalone CLI + Eval)
- **Core Agentic Concept Learned:** Schema validity does not prevent hallucinated citations—pairing Pydantic contracts with a deterministic post-LLM grounding gate ensures every cited `source_id` actually exists in the input evidence before any downstream agent consumes it.
- **Key Design Decisions:**
  - Enforced `validate_research_grounding()` strictly *before* writing `research_pack.json` or `research_brief.md` so ungrounded outputs fail fast with `GroundingError` and leave `outputs/runs/<run_id>/` clean.
  - Made mock synthesis data-driven (`build_mock_research_pack` reads the loaded JSON/CSV fixtures and sorts ads by `days_active` descending) and routed it through `LLMClient.complete_structured()` so offline evals verify the real parsing and telemetry pipeline.
  - Kept `run_research_agent()` composable with injectable dependencies (`settings`, `llm_client`, `logger`, `storage`) and `src/agents/research/run.py` as a thin CLI wrapper for effortless reuse in CrewAI (`CP-07`) and LangGraph (`CP-10`).
- **Tradeoffs & Gotchas:**
  - Adding `python_files = ["test_*.py", "*_test.py", "*_eval.py"]` to `pyproject.toml` makes `uv run pytest -q` execute evals automatically alongside unit tests, avoiding silently skipped graders.
  - When testing `litellm` offline inside a sandbox, `litellm` logs a harmless DNS warning while fetching its remote cost map; mock mode completes cleanly without network access.
- **Reusable Takeaway:** Always separate **schema checks** (shape/types) from **grounding checks** (does every cited ID exist in the retrieved input?), and fail before persisting artifacts.

---

## [2026-12-20] — CP-04: Sub-Agent #2 — Analyst Agent (Deterministic Metrics + LLM + Memory Write-Back)
- **Core Agentic Concept Learned:** Never let an LLM perform paid-media arithmetic; compute KPIs and threshold anomalies deterministically in `pandas`, pass them as read-only evidence, and verify zero numeric drift before persisting artifacts or mutating long-term memory.
- **Key Design Decisions:**
  - Isolated pure-Python KPI and anomaly computation inside `metrics_engine.py` so evals and downstream agents share a single source of truth with zero LLM dependency.
  - Enforced `validate_no_arithmetic_drift()` strictly *before* writing `analytics_report.json`/`analytics_report.md` or appending to `brain/learnings.md` so any hallucinated delta fails fast with `ArithmeticDriftError`.
  - Deduplicated `append_learnings_idempotently()` by both `LEARN-XXX` ID and normalized rule text, with `--dry-run-memory` enabled for safe previews and CI runs.
- **Tradeoffs & Gotchas:**
  - Splitting the recent 7-day window against the prior baseline works cleanly on 30-day exports; for shorter `< 8` day exports, `baseline_df` falls back to the full window to prevent empty-division edge cases.
  - When updating `brain/learnings.md` automatically, mapping recurring anomaly classes to deterministic rules ensures repeated weekly runs compound cleanly without spamming duplicate bullets.
- **Reusable Takeaway:** Deterministic code owns math and memory hygiene; the LLM owns diagnosis, prioritization, and human-readable prose.
