"""Unit and integration tests for CP-03: standalone Research Agent."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import pytest

from src.agents.research import GroundingError, build_mock_research_pack, load_records
from src.agents.research.agent import run_research_agent
from src.agents.research.run import main as research_cli_main
from src.core.config import Settings
from src.core.llm import LLMResponse
from src.core.logging import RunLogger
from src.schemas.research import ResearchInput, ResearchPack


class _StubHallucinatingLLM:
    """Test double that returns a schema-valid ResearchPack with a fake source_id."""

    def __init__(self, bad_pack: ResearchPack) -> None:
        self._bad_pack = bad_pack

    def complete_structured(self, **_: Any) -> LLMResponse[ResearchPack]:
        return LLMResponse[ResearchPack](
            model="stub-model",
            mode="mock",
            raw_text=self._bad_pack.model_dump_json(),
            parsed=self._bad_pack,
            prompt_tokens=10,
            completion_tokens=20,
            cost_usd=0.0,
            latency_ms=1.0,
            attempts=1,
        )


def test_run_research_agent_writes_artifacts_and_logs(tmp_path: Path) -> None:
    """Mock run writes valid JSON + Markdown brief and emits structured JSONL events."""
    logs_dir = tmp_path / "logs"
    outputs_dir = tmp_path / "outputs"
    settings = Settings(
        _env_file=None,
        llm_mode="mock",
        logs_dir=logs_dir,
        outputs_dir=outputs_dir,
    )
    research_input = ResearchInput(
        run_id="run_research_unit_01",
        brief_path="briefs/weekly_ua_sprint.md",
    )

    pack, json_path, md_path = run_research_agent(research_input, settings=settings)

    assert json_path.exists()
    assert md_path.exists()
    reloaded = ResearchPack.model_validate_json(json_path.read_text(encoding="utf-8"))
    assert reloaded == pack
    assert reloaded.app_name == "FocusPulse"
    assert 3 <= len(reloaded.ranked_angles) <= 5

    brief_text = md_path.read_text(encoding="utf-8")
    assert "FocusPulse" in brief_text
    assert "## Ranked Creative Test Angles" in brief_text
    assert reloaded.ranked_angles[0].angle_id in brief_text

    events = RunLogger(run_id="run_research_unit_01", logs_dir=logs_dir).read_events()
    event_names = [e["event"] for e in events]
    assert "agent_started" in event_names
    assert "llm_completion" in event_names
    assert "agent_completed" in event_names


def test_run_research_agent_blocks_hallucinated_llm_output(tmp_path: Path) -> None:
    """GroundingError aborts before writing artifacts when LLM hallucinates a source_id."""
    ads = load_records("data/fixtures/competitor_ads.json")
    reviews = load_records("data/fixtures/app_reviews.json")
    bad_pack = build_mock_research_pack(
        run_id="run_hallucinated",
        app_name="FocusPulse",
        competitor_ads=ads,
        app_reviews=reviews,
    ).model_copy(deep=True)
    bad_pack.competitor_hooks[0].source_id = "AD-999"

    logs_dir = tmp_path / "logs"
    outputs_dir = tmp_path / "outputs"
    settings = Settings(
        _env_file=None,
        llm_mode="mock",
        logs_dir=logs_dir,
        outputs_dir=outputs_dir,
    )
    stub = _StubHallucinatingLLM(bad_pack)

    with pytest.raises(GroundingError, match="AD-999"):
        run_research_agent(
            ResearchInput(run_id="run_hallucinated"),
            settings=settings,
            llm_client=stub,  # type: ignore[arg-type]
        )

    assert not (outputs_dir / "runs" / "run_hallucinated" / "research_pack.json").exists()
    events = RunLogger(run_id="run_hallucinated", logs_dir=logs_dir).read_events()
    assert any(e["event"] == "agent_failed" for e in events)


def test_load_records_supports_csv_fixtures(tmp_path: Path) -> None:
    """Research Agent handles CSV exports and casts days_active/rating to integers."""
    ads_csv = tmp_path / "ads.csv"
    with ads_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source_id", "competitor", "format", "days_active", "hook_text", "cta"])
        writer.writerow(["AD-C1", "Opal", "ugc_video_9x16", "45", "One tap focus.", "Try Free"])
        writer.writerow(["AD-C2", "Forest", "static_1x1", "18", "25 min sprint.", "Install"])
        writer.writerow(["AD-C3", "Freedom", "carousel", "32", "No phone pings.", "Start Now"])

    reviews_csv = tmp_path / "reviews.csv"
    with reviews_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source_id", "app", "store", "rating", "title", "body"])
        writer.writerow(["REV-C1", "Opal", "ios", "2", "Slow setup", "Too many setup screens."])
        writer.writerow(["REV-C2", "Forest", "android", "3", "Rigid timer", "Broke my flow."])

    ads = load_records(ads_csv)
    reviews = load_records(reviews_csv)
    assert isinstance(ads[0]["days_active"], int)
    assert isinstance(reviews[0]["rating"], int)

    settings = Settings(
        _env_file=None,
        llm_mode="mock",
        outputs_dir=tmp_path / "outputs",
        logs_dir=tmp_path / "logs",
    )
    pack, json_path, _ = run_research_agent(
        ResearchInput(
            run_id="run_csv_01",
            competitor_ads_path=str(ads_csv),
            app_reviews_path=str(reviews_csv),
        ),
        settings=settings,
    )
    assert json_path.exists()
    assert pack.competitor_hooks[0].source_id == "AD-C1"


def test_research_cli_main_exits_zero_and_writes_files(tmp_path: Path) -> None:
    """CLI runner exits 0 and writes research_pack.json and research_brief.md."""
    exit_code = research_cli_main(
        [
            "--brief",
            "briefs/weekly_ua_sprint.md",
            "--outputs-dir",
            str(tmp_path / "outputs"),
            "--logs-dir",
            str(tmp_path / "logs"),
            "--run-id",
            "run_cli_test",
        ]
    )
    assert exit_code == 0
    assert (tmp_path / "outputs" / "runs" / "run_cli_test" / "research_pack.json").exists()
    assert (tmp_path / "outputs" / "runs" / "run_cli_test" / "research_brief.md").exists()
