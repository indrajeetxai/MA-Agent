"""CLI entrypoint for standalone Sub-Agent #2: Analyst Agent."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.agents.analyst.agent import run_analyst_agent
from src.core.config import get_settings
from src.core.storage import generate_run_id
from src.schemas.analytics import AnalyticsInput


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for the Analyst Agent runner."""
    parser = argparse.ArgumentParser(
        description="Run Sub-Agent #2 (Analyst Agent) on Meta + Google UAC campaign CSV data."
    )
    parser.add_argument(
        "--csv",
        default="data/fixtures/mock_campaigns.csv",
        help="Path to campaign performance CSV fixture.",
    )
    parser.add_argument("--app-md", default="brain/app.md", help="Path to brain/app.md.")
    parser.add_argument(
        "--skill-md",
        default="skills/ua_diagnostics.md",
        help="Path to skills/ua_diagnostics.md.",
    )
    parser.add_argument(
        "--learnings-md",
        default="brain/learnings.md",
        help="Path to brain/learnings.md.",
    )
    parser.add_argument(
        "--dry-run-memory",
        action="store_true",
        help="Do not append proposed learnings to brain/learnings.md.",
    )
    parser.add_argument(
        "--run-id",
        default=None,
        help="Optional run ID (auto-generated if omitted).",
    )
    parser.add_argument(
        "--outputs-dir",
        default=None,
        help="Optional override for outputs root directory.",
    )
    parser.add_argument(
        "--logs-dir",
        default=None,
        help="Optional override for logs root directory.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Execute the Analyst Agent CLI and print output artifact paths."""
    args = parse_args(argv)
    base_settings = get_settings()

    overrides: dict[str, Path] = {}
    if args.outputs_dir:
        overrides["outputs_dir"] = Path(args.outputs_dir)
    if args.logs_dir:
        overrides["logs_dir"] = Path(args.logs_dir)
    settings = base_settings.model_copy(update=overrides) if overrides else base_settings

    run_id = args.run_id or generate_run_id("analyst")
    analytics_input = AnalyticsInput(
        run_id=run_id,
        campaigns_csv_path=args.csv,
        app_md_path=args.app_md,
        skill_md_path=args.skill_md,
        learnings_md_path=args.learnings_md,
        dry_run_memory=args.dry_run_memory,
    )

    report, json_path, md_path = run_analyst_agent(analytics_input, settings=settings)

    print(f"Analyst run completed: {report.run_id}")
    print(f"  Campaigns     : {len(report.computed_metrics)}")
    print(f"  Anomalies     : {len(report.anomalies)}")
    print(f"  JSON artifact : {json_path}")
    print(f"  Report MD     : {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
