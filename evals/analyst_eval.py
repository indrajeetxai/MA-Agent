"""Deterministic eval harness for Sub-Agent #2: Analyst Agent accuracy & anomaly recall."""

from __future__ import annotations

import math
from pathlib import Path

from pydantic import BaseModel, Field

from src.agents.analyst.agent import build_mock_analytics_report, run_analyst_agent
from src.agents.analyst.metrics_engine import compute_metrics_snapshot
from src.core.config import Settings
from src.schemas.analytics import AnalyticsInput, AnalyticsReport

EXPECTED_SEEDED_ANOMALIES: frozenset[tuple[str, str]] = frozenset(
    {
        ("ios_skan_low_volume", "uac_ios_us_inst_01"),
        ("creative_hook_fatigue", "meta_android_us_inst_01"),
        ("budget_shock_24h", "meta_ios_us_inst_01"),
    }
)


class AnalystEvalResult(BaseModel):
    """Structured grading output for an AnalyticsReport evaluation."""

    passed: bool
    detected_anomalies: int = Field(ge=0)
    expected_anomalies: int = Field(ge=0)
    arithmetic_drift_count: int = Field(ge=0)
    checks: dict[str, bool] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)


def grade_analytics_report(
    report: AnalyticsReport,
    csv_path: Path | str,
    *,
    expected_seeded: frozenset[tuple[str, str]] = EXPECTED_SEEDED_ANOMALIES,
) -> AnalystEvalResult:
    """Grade 3/3 anomaly recall and zero arithmetic drift against metrics_engine.py."""
    snapshot = compute_metrics_snapshot(csv_path)
    errors: list[str] = []
    drift_count = 0

    expected_metrics = {m.campaign_id: m for m in snapshot.computed_metrics}
    actual_metrics = {m.campaign_id: m for m in report.computed_metrics}

    if set(actual_metrics) != set(expected_metrics):
        drift_count += 1
        errors.append(
            f"Campaign ID mismatch: expected {sorted(expected_metrics)}, "
            f"got {sorted(actual_metrics)}."
        )
    else:
        numeric_fields = (
            "spend_usd",
            "impressions",
            "video_3s_views",
            "clicks",
            "installs",
            "trials",
            "d7_revenue_usd",
            "cpi_usd",
            "cpa_trial_usd",
            "d7_roas",
            "hook_rate",
            "ctr",
            "avg_daily_installs_last_7d",
            "baseline_hook_rate",
            "recent_7d_hook_rate",
            "hook_rate_delta_pct",
            "max_24h_budget_delta_pct",
        )
        for cid, exp in expected_metrics.items():
            act = actual_metrics[cid]
            for field in numeric_fields:
                if not math.isclose(
                    float(getattr(exp, field)),
                    float(getattr(act, field)),
                    rel_tol=0.0,
                    abs_tol=1e-6,
                ):
                    drift_count += 1
                    errors.append(
                        f"Drift in {cid}.{field}: expected {getattr(exp, field)}, "
                        f"got {getattr(act, field)}."
                    )

    detected_pairs = {(a.anomaly_type, a.campaign_id) for a in report.anomalies}
    missing_pairs = expected_seeded - detected_pairs
    if missing_pairs:
        errors.append(f"Missing seeded anomalies: {sorted(missing_pairs)}")

    fatigued_ok = any(f.campaign_id == "meta_android_us_inst_01" for f in report.fatigued_creatives)
    if not fatigued_ok:
        errors.append("Expected meta_android_us_inst_01 in fatigued_creatives.")

    checks = {
        "detects_all_seeded_anomalies": len(missing_pairs) == 0,
        "zero_arithmetic_drift": drift_count == 0,
        "flags_fatigued_creative": fatigued_ok,
        "has_recommended_actions": len(report.recommended_actions) >= 3,
    }

    return AnalystEvalResult(
        passed=all(checks.values()),
        detected_anomalies=len(expected_seeded - missing_pairs),
        expected_anomalies=len(expected_seeded),
        arithmetic_drift_count=drift_count,
        checks=checks,
        errors=errors,
    )


def test_analyst_eval_default_fixtures_perfect_recall_and_zero_drift(tmp_path: Path) -> None:
    """Mock Analyst Agent must catch 3/3 seeded anomalies with 0 arithmetic drift."""
    settings = Settings(
        _env_file=None,
        llm_mode="mock",
        outputs_dir=tmp_path / "outputs",
        logs_dir=tmp_path / "logs",
    )
    learnings_copy = tmp_path / "learnings.md"
    learnings_copy.write_text(Path("brain/learnings.md").read_text(encoding="utf-8"))

    analytics_input = AnalyticsInput(
        run_id="eval_analyst_001",
        campaigns_csv_path="data/fixtures/mock_campaigns.csv",
        learnings_md_path=str(learnings_copy),
        dry_run_memory=True,
    )
    report, _, _ = run_analyst_agent(analytics_input, settings=settings)

    result = grade_analytics_report(report, analytics_input.campaigns_csv_path)
    assert result.passed is True, f"Analyst eval failed: {result.errors}"
    assert result.detected_anomalies == 3
    assert result.arithmetic_drift_count == 0
    assert all(result.checks.values())


def test_analyst_eval_catches_arithmetic_drift() -> None:
    """Eval grader must flag numeric drift between report and metrics_engine.py."""
    csv_path = "data/fixtures/mock_campaigns.csv"
    snapshot = compute_metrics_snapshot(csv_path)
    report = build_mock_analytics_report(run_id="eval_analyst_drift", snapshot=snapshot)
    mutated = report.model_copy(deep=True)
    mutated.computed_metrics[0].cpi_usd = round(mutated.computed_metrics[0].cpi_usd + 0.25, 4)

    result = grade_analytics_report(mutated, csv_path)
    assert result.passed is False
    assert result.arithmetic_drift_count == 1
    assert result.checks["zero_arithmetic_drift"] is False
