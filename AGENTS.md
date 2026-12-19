# AGENTS.md — Shared Instructions for All Coding Agents

## 1. Project Goal
Build an end-to-end automated **mobile app paid user-acquisition (Meta Ads + Google UAC)** agent system from scratch using a **local-first, learning-first, checkpoint-led** workflow.

The system starts with plain-text domain memory (`brain/`), mock/fixture data, and standalone framework-agnostic Python sub-agents with strict Pydantic contracts. Once each sub-agent is independently verified and evaluated, they are composed into a **CrewAI** creative pod and then a **LangGraph** stateful end-to-end orchestrator with durable Human-in-the-Loop (HITL) approval gates.

## 2. Architecture Overview
Seven specialized building blocks operate around a shared plain-text operating system and typed run artifacts:

1. **Research (`01_research_agent`)**: Extracts competitor creative hooks and user pain points from Meta Ad Library exports and App Store reviews.
2. **Analyst (`02_analyst_agent`)**: Runs deterministic Python/pandas metrics first, then an LLM interpreter that detects anomalies and writes verified lessons back to `brain/learnings.md`.
3. **Writer (`03_writer_agent`)**: Generates Meta UGC scripts and Google UAC asset bundles grounded in `brain/` memory and attached to testable hypothesis IDs.
4. **Critic (`04_critic_agent`)**: Dual-layer gatekeeper combining deterministic spec/policy rules with an independent LLM-as-a-Judge pass against `brain/taste.md`.
5. **Media (`05_media_agent`)**: Renders static ad variations (9:16, 1:1, 16:9) via Playwright templates and generates UGC storyboards (optional paid image/TTS APIs behind hard caps).
6. **Publisher (`06_publisher_agent`)**: Translates approved asset manifests into validated Meta Marketing API and Google UAC `PAUSED` payloads (mock server -> sandbox -> paused live).
7. **Orchestrator (`07_orchestrator`)**: Wraps the creative pod (CrewAI) and full pipeline (LangGraph `StateGraph`) with cyclic Critic<->Writer retries, SQLite checkpointing, and mandatory human approval interrupts.

## 3. Repository Structure
```text
.
├── AGENTS.md                         # Shared rules for all coding agents
├── START_HERE.md                     # Copy-paste Antigravity launch & repeatable prompts
├── .env.example                      # Environment variable template (no real secrets)
├── .gitignore                        # Excludes secrets, caches, runtime artifacts
├── pyproject.toml                    # Python project & dependencies (created in CP-01)
├── .agents/
│   └── skills/
│       └── build-next-checkpoint/
│           └── SKILL.md              # Repeatable single-checkpoint build skill
├── brain/                            # Plain-text long-term memory (app, icp, taste, learnings, policy)
├── briefs/                           # Short per-run task specifications
├── skills/                           # Domain playbooks (UAC copy rules, UGC hooks, SKAN diagnostics)
├── prompts/                          # Runtime system prompts for each sub-agent
├── src/
│   ├── core/                         # Config, structured logging, LLM wrapper, retry & budget guard
│   ├── schemas/                      # Shared Pydantic v2 input/output contracts
│   ├── agents/                       # Standalone framework-agnostic sub-agent packages
│   └── orchestration/                # CrewAI creative pod (CP-07) & LangGraph StateGraph (CP-10)
├── evals/                            # Golden fixtures, deterministic graders & LLM-as-a-Judge harnesses
├── tests/                            # Pytest unit and integration tests
├── data/
│   ├── fixtures/                     # Committed synthetic CSVs and sample competitor/review fixtures
│   └── local/                        # Gitignored runtime SQLite DBs and large local exports
├── outputs/                          # Gitignored per-run artifacts (outputs/runs/<run_id>/)
├── logs/                             # Gitignored structured JSONL run logs
└── docs/
    ├── plan.md                       # Master checkpoint roadmap & sub-agent contracts
    ├── build-log.md                  # Running execution state across sessions
    ├── learnings.md                  # Architectural takeaways per checkpoint
    └── first-session-prompt.md       # Repeatable trigger prompt reference
```

## 4. Tech Stack & Key Commands
* **Language:** Python 3.12+
* **Package Manager:** `uv`
* **Validation & Config:** `pydantic>=2.0`, `pydantic-settings`
* **LLM Interface:** `litellm` + `tenacity` (supports `LLM_MODE=mock` for offline deterministic tests)
* **Linting / Formatting:** `ruff`
* **Testing / Evals:** `pytest`

Standard commands (available from `CP-01` onward):
```bash
uv sync                               # Install/sync dependencies
uv run ruff check .                   # Lint codebase
uv run ruff format --check .          # Check formatting
uv run pytest -q                      # Run unit + mock-mode eval tests
```

## 5. Build & Learn Guidelines
* **Standalone before frameworks:** Build each sub-agent as a clean, framework-agnostic Python module with a CLI entrypoint and Pydantic input/output models first. Do NOT introduce CrewAI before `CP-07` or LangGraph before `CP-10`.
* **Explain decisions briefly:** Before coding a checkpoint, state the 2–3 key design choices and tradeoffs in plain English so the user builds deep intuition for agentic systems.
* **Deterministic code over prompt hope:** Enforce math (CPI, ROAS, deltas), character limits (UAC 30/90 chars), budget ceilings, and `status="PAUSED"` in Python code—never rely on LLM prompts alone for safety or arithmetic.
* **Minimal, readable code:** Prefer explicit functions, typed models, and clear file I/O over premature abstractions.
* **No force-fitted RAG:** Keep domain knowledge in plain Markdown files under `brain/` through `CP-11`. Only introduce vector retrieval in `CP-12`.

## 6. Checkpoint-Led Execution Rules (MANDATORY)
Every build session MUST advance **strictly ONE checkpoint** and enforce these exact execution rules:
1. **Read project state first:** Read `AGENTS.md`, `docs/plan.md`, `docs/build-log.md`, and `docs/learnings.md`.
2. **Select strictly one checkpoint:** Identify the next unchecked (`[ ]`) checkpoint in `docs/plan.md` whose dependencies are `[x]` and `VERIFIED`. Do NOT jump ahead to future checkpoints.
3. **Auto-install dependencies:** Automatically install any Python packages, CLI tools, or browser binaries (e.g., Playwright Chromium in `CP-08`) required by the current checkpoint via `uv sync` / `uv add`.
4. **Just-in-time API key gating:** NEVER pause upfront for API keys needed by future checkpoints. Only pause to ask the user for an API key at the exact checkpoint that actually requires that key to run or verify (keep `LLM_MODE=mock` and `PUBLISH_MODE=mock` working offline with zero keys by default).
5. **Verify before recording:** Run every verification/acceptance command defined in `docs/plan.md` plus `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pytest -q`. Fix any failures before proceeding.
6. **Auto-update ledgers + Git commit & push:** Immediately after verification passes:
   - Check off (`[x]`) the checkpoint in `docs/plan.md`.
   - Append a complete `VERIFIED` entry to `docs/build-log.md`.
   - Append a concise takeaway to `docs/learnings.md`.
   - Double-check `git status` to ensure `.env`, `outputs/`, `logs/`, and `data/local/` are NOT staged.
   - Run `git add`, `git commit -m "feat(CP-XX): <concise summary>"`, and `git push` to the connected GitHub repo.
7. **Handle blockers cleanly:** If genuinely blocked (e.g., missing required API key for the current checkpoint or missing Git remote), leave the checkpoint `[ ]`, log `BLOCKED` in `docs/build-log.md` with the exact blocker, and stop.
8. **Stop and wait:** Immediately stop after pushing the single verified checkpoint. Give the user a crisp summary of (a) what was built & verified, (b) what to review/learn, and (c) the exact next checkpoint ID, then wait for the user to trigger the next run.

## 7. Security & Safety Rules (NON-NEGOTIABLE)
* **Zero secrets in Git:** Never hardcode API keys, tokens, or account IDs in source files, tests, prompts, or docs. Only read secrets via environment variables loaded from `.env`.
* **Verify `.gitignore`:** Ensure `.env`, `outputs/`, `logs/`, and `data/local/` remain gitignored before every `git add` / `git commit` / `git push`.
* **Spend safety lock:** `PUBLISH_MODE` must default to `mock`. Publisher must hard-fail if any payload attempts `status != "PAUSED"` or exceeds `MAX_DAILY_BUDGET_USD`.
* **Cost guardrails:** All unit tests and CI evals must pass with `LLM_MODE=mock` ($0 spend). Live LLM calls require explicit `LLM_MODE=live` and enforce `MAX_RUN_COST_USD`.
