---
name: build-next-checkpoint
description: Execute strictly ONE unchecked checkpoint from docs/plan.md end-to-end with auto-installed dependencies, verification, ledger updates, and Git commit/push.
---

# Skill: `build-next-checkpoint`

Use this skill whenever the user asks to advance the project by one checkpoint (`CP-01` through `CP-12`).

## Mandatory Execution Procedure

1. **Read Project State First**
   - Read `AGENTS.md`, `docs/plan.md`, `docs/build-log.md`, and `docs/learnings.md` in full before editing code.

2. **Select Strictly ONE Checkpoint**
   - Pick the first unchecked (`[ ]`) checkpoint in `docs/plan.md` whose dependencies are `[x]` and `VERIFIED` in `docs/build-log.md`.
   - Never jump ahead or combine multiple checkpoints.

3. **Explain Key Decisions Briefly**
   - Before writing code, state the 2–3 key architectural choices and tradeoffs for this checkpoint in plain English.

4. **Auto-Install Dependencies & Just-in-Time API Key Gating**
   - Automatically install any Python packages, CLI tools, or browser binaries required by this checkpoint (`uv sync`, `uv add`, Playwright Chromium, etc.).
   - Never ask upfront for API keys needed by future checkpoints. Pause to ask for a key ONLY if the current checkpoint strictly requires it to run or verify (`LLM_MODE=mock` and `PUBLISH_MODE=mock` must work offline with $0 spend).

5. **Implement & Verify**
   - Implement all files listed in `docs/plan.md` for the selected checkpoint following the rules in `AGENTS.md` (standalone before frameworks, deterministic code for math/limits/safety, clean Pydantic v2 contracts).
   - Run every acceptance command listed in `docs/plan.md` for this checkpoint, plus:
     - `uv run ruff check .`
     - `uv run ruff format --check .`
     - `uv run pytest -q`
   - Fix all lint, formatting, or test failures before proceeding.

6. **Update Ledgers & Push to GitHub**
   - Mark the checkpoint `[x]` in `docs/plan.md`.
   - Append a complete `VERIFIED` entry to `docs/build-log.md`.
   - Append a concise architectural takeaway to `docs/learnings.md`.
   - Check `git status` to verify `.env`, `outputs/`, `logs/`, and `data/local/` are NOT tracked or staged.
   - Commit with `feat(CP-XX): <concise summary>` and push to the connected GitHub remote.

7. **Handle Blockers Cleanly**
   - If blocked (e.g., missing required API key for this checkpoint or missing Git remote), leave the checkpoint `[ ]`, log a `BLOCKED` entry in `docs/build-log.md` describing the exact blocker, and stop.

8. **Stop and Report**
   - Immediately stop after pushing the single verified checkpoint.
   - Report: (a) what was built & verified, (b) what to review/learn, and (c) the exact next checkpoint ID. Wait for the user to trigger the next run.
