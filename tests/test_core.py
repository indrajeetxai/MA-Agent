"""Unit tests for CP-01 core infrastructure: config, logging, storage, and LLM wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import BaseModel

from src.core.config import Settings
from src.core.llm import BudgetExceededError, LLMClient, TransientLLMError
from src.core.logging import RunLogger
from src.core.storage import RunStorage, generate_run_id


class SamplePayload(BaseModel):
    headline: str
    score: int


def test_settings_safe_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify safe-by-default offline and spend guardrails."""
    monkeypatch.delenv("LLM_MODE", raising=False)
    monkeypatch.delenv("PUBLISH_MODE", raising=False)
    monkeypatch.delenv("MAX_DAILY_BUDGET_USD", raising=False)
    monkeypatch.delenv("MAX_RUN_COST_USD", raising=False)

    settings = Settings(_env_file=None)
    assert settings.llm_mode == "mock"
    assert settings.publish_mode == "mock"
    assert settings.max_daily_budget_usd == 50.0
    assert settings.max_run_cost_usd == 2.0
    assert settings.enable_paid_media_apis is False
    assert settings.enable_rag is False


def test_run_logger_emits_jsonl(tmp_path: Path) -> None:
    """Verify RunLogger creates a valid JSONL file under logs_dir."""
    run_id = generate_run_id("test")
    logger = RunLogger(run_id=run_id, logs_dir=tmp_path)

    emitted = logger.log_event("checkpoint_started", agent="core", data={"step": 1})
    assert emitted["run_id"] == run_id
    assert logger.log_path.exists()

    events = logger.read_events()
    assert len(events) == 1
    assert events[0]["event"] == "checkpoint_started"
    assert events[0]["data"] == {"step": 1}


def test_run_storage_roundtrip(tmp_path: Path) -> None:
    """Verify RunStorage persists and reloads JSON and Markdown artifacts."""
    storage = RunStorage(run_id="run_test_001", outputs_dir=tmp_path)
    sample = SamplePayload(headline="Focus faster", score=95)

    json_path = storage.write_json("sample.json", sample)
    md_path = storage.write_text("notes/brief.md", "# Sprint Brief\n")

    assert json_path.exists()
    assert md_path.exists()
    assert storage.read_json("sample.json") == {"headline": "Focus faster", "score": 95}
    assert storage.read_text("notes/brief.md") == "# Sprint Brief\n"


def test_llm_client_mock_structured_completion_and_logging(tmp_path: Path) -> None:
    """Verify deterministic mock structured JSON completion and JSONL telemetry."""
    settings = Settings(_env_file=None, llm_mode="mock", max_run_cost_usd=1.0)
    logger = RunLogger(run_id="run_llm_mock", logs_dir=tmp_path)
    client = LLMClient(settings=settings, logger=logger)

    response = client.complete_structured(
        system_prompt="Return a sample payload.",
        user_prompt="Generate one headline.",
        response_model=SamplePayload,
        agent="writer",
        mock_response={"headline": "Stop doomscrolling", "score": 92},
    )

    assert response.mode == "mock"
    assert response.cost_usd == 0.0
    assert response.attempts == 1
    assert response.parsed == SamplePayload(headline="Stop doomscrolling", score=92)

    events = logger.read_events()
    assert len(events) == 1
    assert events[0]["event"] == "llm_completion"
    assert events[0]["agent"] == "writer"
    assert events[0]["data"]["response_model"] == "SamplePayload"


def test_llm_client_retries_on_transient_error(tmp_path: Path) -> None:
    """Verify tenacity retries transient errors and succeeds on retry."""
    settings = Settings(_env_file=None, llm_mode="mock")
    logger = RunLogger(run_id="run_llm_retry", logs_dir=tmp_path)
    client = LLMClient(
        settings=settings,
        logger=logger,
        max_attempts=3,
        retry_min_wait_s=0.01,
        retry_max_wait_s=0.02,
    )

    calls = {"count": 0}

    def flaky_mock() -> dict[str, object]:
        calls["count"] += 1
        if calls["count"] < 3:
            raise TransientLLMError("Simulated 429 rate limit")
        return {"headline": "Recovered after retry", "score": 88}

    response = client.complete_structured(
        system_prompt="System",
        user_prompt="User",
        response_model=SamplePayload,
        mock_response=flaky_mock,
    )

    assert calls["count"] == 3
    assert response.attempts == 3
    assert response.parsed is not None
    assert response.parsed.headline == "Recovered after retry"


def test_llm_client_enforces_cost_cap() -> None:
    """Verify hard BudgetExceededError when projected or cumulative cost exceeds cap."""
    settings = Settings(_env_file=None, llm_mode="mock", max_run_cost_usd=0.50)
    client = LLMClient(settings=settings)

    # First call within cap succeeds
    first = client.complete_structured(
        system_prompt="System",
        user_prompt="User",
        response_model=SamplePayload,
        mock_response={"headline": "Call 1", "score": 80},
        simulated_cost_usd=0.30,
    )
    assert first.cost_usd == 0.30
    assert client.total_cost_usd == pytest.approx(0.30)

    # Second call would bring total to $0.60 > $0.50 cap
    with pytest.raises(BudgetExceededError):
        client.complete_structured(
            system_prompt="System",
            user_prompt="User",
            response_model=SamplePayload,
            mock_response={"headline": "Call 2", "score": 81},
            simulated_cost_usd=0.30,
        )
