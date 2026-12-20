"""Standalone Analyst Agent (02_analyst_agent) with drift checks and idempotent memory."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from src.agents.analyst.metrics_engine import MetricsSnapshot, compute_metrics_snapshot
from src.core.config import Settings, get_settings
from src.core.llm import LLMClient
from src.core.logging import RunLogger
from src.core.storage import RunStorage
from src.schemas.analytics import (
    AnalyticsInput,
    AnalyticsReport,
    CampaignMetrics,
    ProposedLearning,
)

DEFAULT_PROMPT_PATH = Path("prompts/02_analyst_agent.md")

_NUMERIC_METRIC_FIELDS: tuple[str, ...] = (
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


class ArithmeticDriftError(ValueError):
    """Raised when LLM output diverges from deterministic metrics_engine.py values."""


def _normalize_rule_text(text: str) -> str:
    lowered = text.casefold()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_existing_learnings(content: str) -> tuple[set[str], set[str]]:
    """Extract existing LEARN-XXX IDs and normalized rule texts from brain/learnings.md."""
    ids = set(re.findall(r"\[(LEARN-\d{3,})\]", content))
    rules: set[str] = set()
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped.startswith("- **[LEARN-"):
            continue
        match = re.search(r"\*\*:\*\*\s*(.+?)(?:\s*\|\s*Evidence:|$)", stripped)
        if not match:
            match = re.search(r":\*\*\s*(.+?)(?:\s*\|\s*Evidence:|$)", stripped)
        if match:
            rules.add(_normalize_rule_text(match.group(1)))
    return ids, rules


def append_learnings_idempotently(
    learnings_path: Path | str,
    proposed: list[ProposedLearning],
    *,
    dry_run: bool = False,
) -> tuple[list[ProposedLearning], list[ProposedLearning]]:
    """Append only non-duplicate ProposedLearning entries to brain/learnings.md.

    Returns (appended_learnings, skipped_duplicates).
    """
    target = Path(learnings_path)
    existing_text = target.read_text(encoding="utf-8") if target.exists() else ""
    existing_ids, existing_rules = _parse_existing_learnings(existing_text)

    appended: list[ProposedLearning] = []
    skipped: list[ProposedLearning] = []

    for item in proposed:
        norm_rule = _normalize_rule_text(item.rule)
        if item.learning_id in existing_ids or norm_rule in existing_rules:
            skipped.append(item)
            continue
        appended.append(item)
        existing_ids.add(item.learning_id)
        existing_rules.add(norm_rule)

    if appended and not dry_run:
        lines_to_add = [
            f"- **[{item.learning_id}] ({item.category}):** {item.rule} | Evidence: {item.evidence}"
            for item in appended
        ]
        prefix = ""
        if existing_text and not existing_text.endswith("\n"):
            prefix = "\n"
        updated = existing_text + prefix + "\n".join(lines_to_add) + "\n"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(updated, encoding="utf-8")

    return appended, skipped


def build_user_prompt(
    *,
    run_id: str,
    snapshot: MetricsSnapshot,
    app_md: str,
    skill_md: str,
    learnings_md: str,
) -> str:
    """Assemble the grounded user prompt carrying exact deterministic metrics."""
    payload = {
        "period_start": snapshot.period_start,
        "period_end": snapshot.period_end,
        "computed_metrics": [m.model_dump(mode="json") for m in snapshot.computed_metrics],
        "anomalies": [a.model_dump(mode="json") for a in snapshot.anomalies],
        "fatigued_creatives": [f.model_dump(mode="json") for f in snapshot.fatigued_creatives],
    }
    return "\n\n".join(
        [
            f"Run ID: {run_id}",
            "## App Context & KPI Targets (brain/app.md)\n" + app_md.strip(),
            "## UA Diagnostics Playbook (skills/ua_diagnostics.md)\n" + skill_md.strip(),
            "## Existing Verified Learnings (brain/learnings.md)\n" + learnings_md.strip(),
            "## Deterministic Metrics Payload (copy EXACTLY — zero rounding or edits)\n"
            + json.dumps(payload, indent=2),
        ]
    )


def build_mock_analytics_report(
    *,
    run_id: str,
    snapshot: MetricsSnapshot,
) -> AnalyticsReport:
    """Generate a deterministic, zero-drift AnalyticsReport from MetricsSnapshot."""
    recommended_actions: list[str] = []
    proposed_learnings: list[ProposedLearning] = []

    for anomaly in snapshot.anomalies:
        if anomaly.anomaly_type == "ios_skan_low_volume":
            recommended_actions.append(
                f"Consolidate fragmented iOS ad sets/campaigns or cautiously raise budget on "
                f"{anomaly.campaign_id} ({anomaly.observed_value:.2f} installs/day) to clear "
                f"the {anomaly.threshold_value:.0f} installs/day SKAN privacy threshold."
            )
            proposed_learnings.append(
                ProposedLearning(
                    learning_id="LEARN-003",
                    category="ios_skan",
                    rule=(
                        "Keep iOS UA campaigns at or above 40 installs/day by consolidating ad "
                        "sets before adding new optimization splits."
                    ),
                    evidence=(
                        f"{anomaly.campaign_id} averaged {anomaly.observed_value:.2f} installs/day "
                        f"({snapshot.period_start} to {snapshot.period_end})."
                    ),
                )
            )
        elif anomaly.anomaly_type == "creative_hook_fatigue":
            recommended_actions.append(
                f"Refresh the 0–3s visual and spoken hook on {anomaly.campaign_id} immediately "
                f"({anomaly.observed_value:.2f}% hook-rate drop) while keeping the core offer "
                "and CTA unchanged."
            )
            proposed_learnings.append(
                ProposedLearning(
                    learning_id="LEARN-004",
                    category="creative_fatigue",
                    rule=(
                        "Queue a fresh 0–3s hook variation whenever a creative's recent 7-day "
                        "3s hook rate drops more than 40% below baseline."
                    ),
                    evidence=(
                        f"{anomaly.campaign_id} experienced a {anomaly.observed_value:.2f}% "
                        "relative hook-rate decline."
                    ),
                )
            )
        elif anomaly.anomaly_type == "budget_shock_24h":
            recommended_actions.append(
                f"Freeze further scaling on {anomaly.campaign_id} for 72 hours after its "
                f"{anomaly.observed_value:.2f}% 24h budget shift until CPI stabilizes."
            )
            proposed_learnings.append(
                ProposedLearning(
                    learning_id="LEARN-005",
                    category="pacing_and_safety",
                    rule=(
                        "Enforce automated 20% maximum 24h budget step checks before approving "
                        "Meta or UAC campaign scaling edits."
                    ),
                    evidence=(
                        f"{anomaly.campaign_id} recorded a {anomaly.observed_value:.2f}% "
                        "day-over-day budget change."
                    ),
                )
            )

    if not recommended_actions:
        recommended_actions.append(
            "All monitored campaigns are within diagnostic guardrails; continue weekly "
            "creative testing with <= 20% daily budget steps."
        )

    total_spend = sum(m.spend_usd for m in snapshot.computed_metrics)
    total_installs = sum(m.installs for m in snapshot.computed_metrics)
    summary_lines = [
        f"Analyzed {len(snapshot.computed_metrics)} campaigns from {snapshot.period_start} "
        f"to {snapshot.period_end} (total spend ${total_spend:,.2f}, {total_installs:,} installs).",
        f"Detected {len(snapshot.anomalies)} anomaly finding(s) and "
        f"{len(snapshot.fatigued_creatives)} fatigued creative(s).",
    ]
    if snapshot.anomalies:
        summary_lines.append(
            "Flagged issues: "
            + "; ".join(f"{a.anomaly_type} on {a.campaign_id}" for a in snapshot.anomalies)
            + "."
        )
    summary_lines.append(
        "All metrics are sourced directly from metrics_engine.py with zero LLM recalculation."
    )

    return AnalyticsReport(
        run_id=run_id,
        period_start=snapshot.period_start,
        period_end=snapshot.period_end,
        computed_metrics=snapshot.computed_metrics,
        anomalies=snapshot.anomalies,
        fatigued_creatives=snapshot.fatigued_creatives,
        recommended_actions=recommended_actions,
        proposed_learnings=proposed_learnings,
        summary_markdown="\n".join(summary_lines),
    )


def validate_no_arithmetic_drift(report: AnalyticsReport, snapshot: MetricsSnapshot) -> None:
    """Verify 0 arithmetic drift between AnalyticsReport and deterministic MetricsSnapshot."""
    errors: list[str] = []

    if report.period_start != snapshot.period_start or report.period_end != snapshot.period_end:
        errors.append(
            f"Period mismatch: expected {snapshot.period_start}..{snapshot.period_end}, "
            f"got {report.period_start}..{report.period_end}."
        )

    expected_by_id: dict[str, CampaignMetrics] = {
        m.campaign_id: m for m in snapshot.computed_metrics
    }
    actual_by_id: dict[str, CampaignMetrics] = {m.campaign_id: m for m in report.computed_metrics}

    if set(actual_by_id) != set(expected_by_id):
        errors.append(
            f"Campaign set mismatch: expected {sorted(expected_by_id)}, got {sorted(actual_by_id)}."
        )
    else:
        for cid, expected in expected_by_id.items():
            actual = actual_by_id[cid]
            for field in _NUMERIC_METRIC_FIELDS:
                exp_val = float(getattr(expected, field))
                act_val = float(getattr(actual, field))
                if not math.isclose(exp_val, act_val, rel_tol=0.0, abs_tol=1e-6):
                    errors.append(
                        f"Metric drift on {cid}.{field}: expected {exp_val}, got {act_val}."
                    )

    expected_anomalies = {
        (a.anomaly_type, a.campaign_id): a.observed_value for a in snapshot.anomalies
    }
    actual_anomalies = {(a.anomaly_type, a.campaign_id): a.observed_value for a in report.anomalies}
    if set(actual_anomalies) != set(expected_anomalies):
        errors.append(
            f"Anomaly set mismatch: expected {sorted(expected_anomalies)}, "
            f"got {sorted(actual_anomalies)}."
        )
    else:
        for key, exp_val in expected_anomalies.items():
            act_val = actual_anomalies[key]
            if not math.isclose(exp_val, act_val, rel_tol=0.0, abs_tol=1e-6):
                errors.append(f"Anomaly value drift on {key}: expected {exp_val}, got {act_val}.")

    expected_fatigued = {(f.creative_id, f.campaign_id) for f in snapshot.fatigued_creatives}
    actual_fatigued = {(f.creative_id, f.campaign_id) for f in report.fatigued_creatives}
    if actual_fatigued != expected_fatigued:
        errors.append(
            f"Fatigued creative mismatch: expected {sorted(expected_fatigued)}, "
            f"got {sorted(actual_fatigued)}."
        )

    if errors:
        raise ArithmeticDriftError(
            "AnalyticsReport failed deterministic drift check: " + "; ".join(errors)
        )


def render_analytics_report_markdown(
    report: AnalyticsReport,
    *,
    appended_learnings: list[ProposedLearning] | None = None,
    skipped_learnings: list[ProposedLearning] | None = None,
    dry_run_memory: bool = False,
) -> str:
    """Render a human-readable Markdown diagnostics report."""
    lines: list[str] = [
        "# Paid UA Analytics Report",
        "",
        f"- **Run ID:** `{report.run_id}`",
        f"- **Window:** `{report.period_start}` to `{report.period_end}`",
        f"- **Campaigns Analyzed:** {len(report.computed_metrics)}",
        f"- **Anomalies Flagged:** {len(report.anomalies)}",
        f"- **Fatigued Creatives:** {len(report.fatigued_creatives)}",
        "",
        "## Executive Summary",
        report.summary_markdown,
        "",
        "## Deterministic Campaign Metrics",
        "",
        "| Campaign | Channel | OS | Spend | Installs | CPI | D7 ROAS | 3s Hook | 7d Installs/d | "
        "Hook Δ% | Max 24h Budget Δ% |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for m in report.computed_metrics:
        lines.append(
            f"| `{m.campaign_id}` | {m.channel} | {m.os} | ${m.spend_usd:,.2f} | "
            f"{m.installs:,} | ${m.cpi_usd:.2f} | {m.d7_roas:.2%} | {m.hook_rate:.2%} | "
            f"{m.avg_daily_installs_last_7d:.2f} | {m.hook_rate_delta_pct:+.2f}% | "
            f"{m.max_24h_budget_delta_pct:.2f}% |"
        )

    lines.extend(["", "## Detected Anomalies"])
    if not report.anomalies:
        lines.append("\nNo anomalies detected.")
    else:
        for anomaly in report.anomalies:
            lines.extend(
                [
                    "",
                    f"- **`{anomaly.anomaly_type}` ({anomaly.severity}) — "
                    f"`{anomaly.campaign_id}`**",
                    f"  - Observed: `{anomaly.observed_value}` vs threshold "
                    f"`{anomaly.threshold_value}` (`{anomaly.metric_name}`)",
                    f"  - {anomaly.summary}",
                ]
            )

    lines.extend(["", "## Recommended Actions"])
    for action in report.recommended_actions:
        lines.append(f"- {action}")

    lines.extend(["", "## Proposed Learnings"])
    if not report.proposed_learnings:
        lines.append("\nNo new learnings proposed.")
    else:
        mode_note = " (dry-run; `brain/learnings.md` not modified)" if dry_run_memory else ""
        appended_ids = {item.learning_id for item in (appended_learnings or [])}
        skipped_ids = {item.learning_id for item in (skipped_learnings or [])}
        lines.append(f"\nMemory status{mode_note}:")
        for item in report.proposed_learnings:
            if item.learning_id in skipped_ids:
                tag = "skipped-duplicate"
            elif item.learning_id in appended_ids:
                tag = "would-append" if dry_run_memory else "appended"
            else:
                tag = "proposed"
            lines.append(
                f"- **[{item.learning_id}] ({item.category}, `{tag}`):** "
                f"{item.rule} | Evidence: {item.evidence}"
            )

    return "\n".join(lines).rstrip() + "\n"


def run_analyst_agent(
    analytics_input: AnalyticsInput,
    *,
    settings: Settings | None = None,
    llm_client: LLMClient | None = None,
    logger: RunLogger | None = None,
    storage: RunStorage | None = None,
    prompt_path: Path | str = DEFAULT_PROMPT_PATH,
) -> tuple[AnalyticsReport, Path, Path]:
    """Execute Sub-Agent #2 end-to-end with zero-drift verification and idempotent memory."""
    resolved_settings = settings or get_settings()
    run_logger = logger or RunLogger(
        run_id=analytics_input.run_id,
        logs_dir=resolved_settings.logs_dir,
    )
    run_storage = storage or RunStorage(
        run_id=analytics_input.run_id,
        outputs_dir=resolved_settings.outputs_dir,
    )
    client = llm_client or LLMClient(settings=resolved_settings, logger=run_logger)

    run_logger.log_event(
        "agent_started",
        agent="02_analyst_agent",
        data={
            "campaigns_csv_path": analytics_input.campaigns_csv_path,
            "dry_run_memory": analytics_input.dry_run_memory,
            "llm_mode": resolved_settings.llm_mode,
        },
    )

    snapshot = compute_metrics_snapshot(analytics_input.campaigns_csv_path)

    system_prompt = Path(prompt_path).read_text(encoding="utf-8")
    app_md = Path(analytics_input.app_md_path).read_text(encoding="utf-8")
    skill_md = Path(analytics_input.skill_md_path).read_text(encoding="utf-8")
    learnings_path = Path(analytics_input.learnings_md_path)
    learnings_md = learnings_path.read_text(encoding="utf-8") if learnings_path.exists() else ""

    user_prompt = build_user_prompt(
        run_id=analytics_input.run_id,
        snapshot=snapshot,
        app_md=app_md,
        skill_md=skill_md,
        learnings_md=learnings_md,
    )

    mock_payload = (
        build_mock_analytics_report(run_id=analytics_input.run_id, snapshot=snapshot)
        if resolved_settings.llm_mode == "mock"
        else None
    )

    response = client.complete_structured(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_model=AnalyticsReport,
        agent="02_analyst_agent",
        mock_response=mock_payload,
    )
    if response.parsed is None:
        raise ValueError("LLMClient returned no parsed AnalyticsReport.")
    report = response.parsed

    try:
        validate_no_arithmetic_drift(report, snapshot)
    except ArithmeticDriftError as exc:
        run_logger.log_event(
            "agent_failed",
            agent="02_analyst_agent",
            level="ERROR",
            data={"error_type": "ArithmeticDriftError", "message": str(exc)},
        )
        raise

    appended, skipped = append_learnings_idempotently(
        learnings_path,
        report.proposed_learnings,
        dry_run=analytics_input.dry_run_memory,
    )

    json_path = run_storage.write_json("analytics_report.json", report)
    md_path = run_storage.write_text(
        "analytics_report.md",
        render_analytics_report_markdown(
            report,
            appended_learnings=appended,
            skipped_learnings=skipped,
            dry_run_memory=analytics_input.dry_run_memory,
        ),
    )

    run_logger.log_event(
        "agent_completed",
        agent="02_analyst_agent",
        data={
            "campaigns_analyzed": len(report.computed_metrics),
            "anomalies_detected": len(report.anomalies),
            "fatigued_creatives": len(report.fatigued_creatives),
            "learnings_appended": len(appended),
            "learnings_skipped": len(skipped),
            "dry_run_memory": analytics_input.dry_run_memory,
            "analytics_report_json": str(json_path),
            "analytics_report_md": str(md_path),
        },
    )

    return report, json_path, md_path
