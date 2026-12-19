# Antigravity Session Prompts — Setup & Repeatable Checkpoint Commands

See `START_HERE.md` at the repo root for the same two copy-paste prompts.

---

## Block A — Initial Setup + Checkpoint 1 (Run Once Right After Unzipping)

```text
Read `AGENTS.md`, `docs/plan.md`, `docs/build-log.md`, and `.agents/skills/build-next-checkpoint/SKILL.md` in full before taking any action.

Perform initial repository setup and immediately build Checkpoint 1 (`CP-01`) by following these exact steps in order:

1. **Audit the Unzipped Scaffold:**
   - Verify that all expected files (`AGENTS.md`, `START_HERE.md`, `.env.example`, `.gitignore`, `.agents/skills/build-next-checkpoint/SKILL.md`, `prompts/01_research_agent.md`, and `docs/*`) and planned directories from `docs/plan.md` exist at the repository root.
   - Fix any minor path or formatting issues automatically if found.

2. **Complete Git, GitHub & Local Environment Setup Automatically:**
   - Verify Git status and the connected GitHub remote (`git remote -v`). If Git is not initialized yet, initialize it cleanly; if a remote is missing, pause only to ask for the GitHub remote URL.
   - Copy `.env.example` to `.env` if `.env` does not already exist (verify `.env` is ignored by `.gitignore`). Do NOT block or ask for API keys that are not required for `CP-01` (`LLM_MODE=mock` is the default).
   - Commit the `CP-00` starter scaffold (`chore(CP-00): initialize paid-ua-agents starter scaffold`) and push it to the connected GitHub remote.
   - Verify Python 3.12+ and `uv` (install/configure the virtual environment cleanly), and run a quick environment health check (`git status`, Python/uv version check, `.gitignore` verification) to confirm everything is green.

3. **Execute Checkpoint 1 (`CP-01`) via `build-next-checkpoint`:**
   - Trigger and follow `.agents/skills/build-next-checkpoint/SKILL.md` for `CP-01`.
   - Implement strictly `CP-01`, auto-installing all required dependencies (`uv sync` / `uv add`).
   - Pause to ask me for an API key ONLY if `CP-01` strictly requires one (it should run fully offline in `LLM_MODE=mock`).
   - Run all `CP-01` acceptance checks (`uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest -q`) and fix any failures until green.
   - Update `docs/plan.md` (mark `CP-01` `[x]`), append a `VERIFIED` entry to `docs/build-log.md`, and append a concise entry to `docs/learnings.md`.
   - Confirm no secrets, runtime outputs, or logs are tracked, then run `git add`, `git commit`, and `git push` for `CP-01` to my connected GitHub repo.

4. **Stop and Report:**
   - Stop immediately after `CP-01` is pushed—do NOT start `CP-02`.
   - Give me a crisp summary of: (a) what was set up and verified, (b) what was built in `CP-01` and its test results, (c) key learning takeaways & files I should review, and (d) confirmation that we are ready for `CP-02`.
```

---

## Block B — Run Next Checkpoint (Repeatable for `CP-02` through `CP-12`)

```text
Run the `build-next-checkpoint` skill (`.agents/skills/build-next-checkpoint/SKILL.md`) now.

1. Read `AGENTS.md`, `docs/plan.md`, `docs/build-log.md`, and `docs/learnings.md` to verify completed work so far and identify the exact next unchecked checkpoint whose dependencies are met.
2. Build and verify strictly that single checkpoint: auto-install any dependencies it requires, and pause to ask me for an API key ONLY if this specific checkpoint actually requires one to proceed.
3. Once all acceptance checks, linting, and tests pass, update `docs/plan.md`, `docs/build-log.md`, and `docs/learnings.md`, verify no secrets are tracked, and run `git add`, `git commit`, and `git push` to my connected GitHub repo.
4. Stop immediately after pushing and give me a concise summary (what was built, how it was verified, what I should review/learn, and the exact next checkpoint ID), then wait for me to trigger the next run.
```

---

## How to Use Cleanly Across Fresh Sessions
1. **Run Block A once** right after unzipping into your empty repo folder. It audits the scaffold, commits and pushes `CP-00`, sets up your local environment and `.env`, and immediately builds, verifies, commits, and pushes `CP-01`.
2. **Open a fresh Antigravity session** for each subsequent checkpoint so context stays sharp.
3. **Paste Block B** to advance strictly one checkpoint at a time (`CP-02` -> `CP-03` -> ... -> `CP-12`), auto-installing dependencies, updating ledgers, and committing/pushing to GitHub automatically.
