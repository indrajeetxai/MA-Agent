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
