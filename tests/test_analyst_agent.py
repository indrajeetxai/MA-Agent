"""Unit and integration tests for Sub-Agent #2: Analyst Agent."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.agents.analyst.agent import (
    ArithmeticDriftError,
    append_learnings_idempotently,
    build_mock_analytics_report,
    run_analyst_agent,
    validate_no_arithmetic_drift,
)
from src.agents.analyst.metrics_engine import compute_metrics_snapshot
from src.agents.analyst.run import main as cli_main
from src.core.config import Settings
from src.core.llm import LLMClient, LLMResponse
from src.schemas.analytics import AnalyticsInput, AnalyticsReport, ProposedLearning


def test_metrics_engine_detects_all_three_seeded_anomalies() -> None:
    """metrics_engine.py must compute exact KPIs and catch all 3 seeded anomalies."""
    snapshot = compute_metrics_snapshot("data/fixtures/mock_campaigns.csv")

    assert len(snapshot.computed_metrics) == 4
    by_type = {a.anomaly_type: a for a in snapshot.anomalies}
    assert set(by_type) == {
        "ios_skan_low_volume",
        "creative_hook_fatigue",
        "budget_shock_24h",
    }

    assert by_type["ios_skan_low_volume"].campaign_id == "uac_ios_us_inst_01"
    assert by_type["ios_skan_low_volume"].observed_value < 40.0

    assert by_type["creative_hook_fatigue"].campaign_id == "meta_android_us_inst_01"
    assert by_type["creative_hook_fatigue"].observed_value > 40.0

    assert by_type["budget_shock_24h"].campaign_id == "meta_ios_us_inst_01"
    assert by_type["budget_shock_24h"].observed_value > 20.0

    assert len(snapshot.fatigued_creatives) == 1
    assert snapshot.fatigued_creatives[0].campaign_id == "meta_android_us_inst_01"


def test_drift_gate_rejects_mutated_metric() -> None:
    """validate_no_arithmetic_drift must hard-fail if LLM alters any deterministic metric."""
    snapshot = compute_metrics_snapshot("data/fixtures/mock_campaigns.csv")
    report = build_mock_analytics_report(run_id="drift_test", snapshot=snapshot)
    mutated = report.model_copy(deep=True)
    mutated.computed_metrics[0].d7_roas = round(mutated.computed_metrics[0].d7_roas + 0.05, 4)

    with pytest.raises(ArithmeticDriftError, match="d7_roas"):
        validate_no_arithmetic_drift(mutated, snapshot)


def test_run_analyst_agent_fails_before_writing_on_drift(tmp_path: Path) -> None:
    """Analyst Agent must abort without persisting artifacts when drift check fails."""
    settings = Settings(
        _env_file=None,
        llm_mode="mock",
        outputs_dir=tmp_path / "outputs",
        logs_dir=tmp_path / "logs",
    )
    learnings_copy = tmp_path / "learnings.md"
    learnings_copy.write_text("# Learnings\n", encoding="utf-8")

    snapshot = compute_metrics_snapshot("data/fixtures/mock_campaigns.csv")
    bad_report = build_mock_analytics_report(run_id="bad_run", snapshot=snapshot)
    bad_report.computed_metrics[0].installs += 5

    class DriftLLMClient(LLMClient):
        def complete_structured(self, **kwargs):  # type: ignore[override]
            return LLMResponse(
                model="mock-drift",
                mode="mock",
                raw_text=bad_report.model_dump_json(),
                parsed=bad_report,
                prompt_tokens=1,
                completion_tokens=1,
                cost_usd=0.0,
            )

    analytics_input = AnalyticsInput(
        run_id="bad_run",
        learnings_md_path=str(learnings_copy),
        dry_run_memory=False,
    )
    with pytest.raises(ArithmeticDriftError):
        run_analyst_agent(
            analytics_input,
            settings=settings,
            llm_client=DriftLLMClient(settings=settings),
        )

    assert not (tmp_path / "outputs" / "runs" / "bad_run" / "analytics_report.json").exists()
    assert learnings_copy.read_text(encoding="utf-8") == "# Learnings\n"


def test_idempotent_memory_append_skips_duplicates_by_id_and_rule(tmp_path: Path) -> None:
    """Duplicate learnings must not be re-appended even across repeated runs."""
    learnings_path = tmp_path / "learnings.md"
    initial = (
        "# FocusPulse — Verified Paid UA Learnings\n\n"
        "- **[LEARN-001] (creative_hook):** Demo-first hooks win on Android. | "
        "Evidence: Control cohort.\n"
    )
    learnings_path.write_text(initial, encoding="utf-8")

    batch = [
        ProposedLearning(
            learning_id="LEARN-001",
            category="creative_hook",
            rule="Completely different wording but same ID.",
            evidence="Test.",
        ),
        ProposedLearning(
            learning_id="LEARN-099",
            category="creative_hook",
            rule="demo first hooks win on android",
            evidence="Normalized duplicate rule text.",
        ),
        ProposedLearning(
            learning_id="LEARN-003",
            category="ios_skan",
            rule="Keep iOS campaigns >= 40 installs/day for SKAN signal.",
            evidence="uac_ios_us_inst_01.",
        ),
    ]

    appended_1, skipped_1 = append_learnings_idempotently(learnings_path, batch, dry_run=False)
    assert [x.learning_id for x in appended_1] == ["LEARN-003"]
    assert len(skipped_1) == 2

    # Second call with exact same batch must append nothing
    appended_2, skipped_2 = append_learnings_idempotently(learnings_path, batch, dry_run=False)
    assert appended_2 == []
    assert len(skipped_2) == 3

    final_text = learnings_path.read_text(encoding="utf-8")
    assert final_text.count("[LEARN-003]") == 1


def test_cli_dry_run_memory_writes_artifacts_without_mutating_brain(tmp_path: Path) -> None:
    """CLI with --dry-run-memory writes JSON + MD and leaves learnings.md untouched."""
    learnings_copy = tmp_path / "learnings.md"
    original_content = Path("brain/learnings.md").read_text(encoding="utf-8")
    learnings_copy.write_text(original_content, encoding="utf-8")

    exit_code = cli_main(
        [
            "--csv",
            "data/fixtures/mock_campaigns.csv",
            "--learnings-md",
            str(learnings_copy),
            "--dry-run-memory",
            "--run-id",
            "cli_analyst_test",
            "--outputs-dir",
            str(tmp_path / "outputs"),
            "--logs-dir",
            str(tmp_path / "logs"),
        ]
    )
    assert exit_code == 0

    run_dir = tmp_path / "outputs" / "runs" / "cli_analyst_test"
    json_path = run_dir / "analytics_report.json"
    md_path = run_dir / "analytics_report.md"
    assert json_path.exists()
    assert md_path.exists()

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    report = AnalyticsReport.model_validate(payload)
    assert len(report.anomalies) == 3
    assert learnings_copy.read_text(encoding="utf-8") == original_content
