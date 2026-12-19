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
