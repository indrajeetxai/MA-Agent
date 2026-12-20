"""CLI entrypoint for standalone Sub-Agent #1: Research Agent."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.agents.research.agent import run_research_agent
from src.core.config import get_settings
from src.core.storage import generate_run_id
from src.schemas.research import ResearchInput


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for the Research Agent runner."""
    parser = argparse.ArgumentParser(
        description="Run Sub-Agent #1 (Research Agent) on competitor ads and app reviews."
    )
    parser.add_argument(
        "--brief",
        default=None,
        help="Optional sprint brief Markdown path (e.g., briefs/weekly_ua_sprint.md).",
    )
    parser.add_argument("--app-md", default="brain/app.md", help="Path to brain/app.md.")
    parser.add_argument("--icp-md", default="brain/icp.md", help="Path to brain/icp.md.")
    parser.add_argument(
        "--skill-md",
        default="skills/competitor_teardown.md",
        help="Path to skills/competitor_teardown.md.",
    )
    parser.add_argument(
        "--competitor-ads",
        default="data/fixtures/competitor_ads.json",
        help="Path to competitor ads JSON or CSV fixture.",
    )
    parser.add_argument(
        "--app-reviews",
        default="data/fixtures/app_reviews.json",
        help="Path to app reviews JSON or CSV fixture.",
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
    """Execute the Research Agent CLI and print output artifact paths."""
    args = parse_args(argv)
    base_settings = get_settings()

    overrides: dict[str, Path] = {}
    if args.outputs_dir:
        overrides["outputs_dir"] = Path(args.outputs_dir)
    if args.logs_dir:
        overrides["logs_dir"] = Path(args.logs_dir)
    settings = base_settings.model_copy(update=overrides) if overrides else base_settings

    run_id = args.run_id or generate_run_id("research")
    research_input = ResearchInput(
        run_id=run_id,
        app_md_path=args.app_md,
        icp_md_path=args.icp_md,
        skill_md_path=args.skill_md,
        competitor_ads_path=args.competitor_ads,
        app_reviews_path=args.app_reviews,
        brief_path=args.brief,
    )

    pack, json_path, md_path = run_research_agent(research_input, settings=settings)

    print(f"Research run completed: {pack.run_id}")
    print(f"  Ranked angles : {len(pack.ranked_angles)}")
    print(f"  JSON artifact : {json_path}")
    print(f"  Brief artifact: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
