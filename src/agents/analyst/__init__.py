"""Standalone Analyst Agent (02_analyst_agent) package."""

from src.agents.analyst.agent import (
    ArithmeticDriftError,
    append_learnings_idempotently,
    build_mock_analytics_report,
    render_analytics_report_markdown,
    run_analyst_agent,
    validate_no_arithmetic_drift,
)
from src.agents.analyst.metrics_engine import (
    BUDGET_SHOCK_THRESHOLD_PCT,
    HOOK_FATIGUE_DROP_THRESHOLD_PCT,
    SKAN_MIN_DAILY_INSTALLS,
    MetricsSnapshot,
    compute_metrics_snapshot,
    load_campaigns_dataframe,
)

__all__ = [
    "BUDGET_SHOCK_THRESHOLD_PCT",
    "HOOK_FATIGUE_DROP_THRESHOLD_PCT",
    "SKAN_MIN_DAILY_INSTALLS",
    "ArithmeticDriftError",
    "MetricsSnapshot",
    "append_learnings_idempotently",
    "build_mock_analytics_report",
    "compute_metrics_snapshot",
    "load_campaigns_dataframe",
    "render_analytics_report_markdown",
    "run_analyst_agent",
    "validate_no_arithmetic_drift",
]
