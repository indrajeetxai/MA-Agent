"""Standalone Research Agent (01_research_agent) with deterministic grounding checks."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any, cast

from src.core.config import Settings, get_settings
from src.core.llm import LLMClient
from src.core.logging import RunLogger
from src.core.storage import RunStorage
from src.schemas.common import HookType, Severity
from src.schemas.research import (
    CompetitorAdFormat,
    CompetitorHook,
    RankedAngle,
    RecommendedAngleFormat,
    ResearchInput,
    ResearchPack,
    UserPainPoint,
)

DEFAULT_PROMPT_PATH = Path("prompts/01_research_agent.md")

_VALID_AD_FORMATS: set[str] = {
    "ugc_video_9x16",
    "static_1x1",
    "motion_graphic",
    "playable",
    "carousel",
}


class GroundingError(ValueError):
    """Raised when a ResearchPack cites ungrounded source_ids or broken internal links."""


def load_records(path: Path | str) -> list[dict[str, Any]]:
    """Load competitor ad or app review records from a .json or .csv file."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"Fixture file not found: {target}")

    suffix = target.suffix.lower()
    if suffix == ".json":
        payload = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(payload, list) or not payload:
            raise ValueError(f"JSON fixture must be a non-empty list of objects: {target}")
        if not all(isinstance(item, dict) for item in payload):
            raise ValueError(f"JSON fixture items must be objects: {target}")
        return payload

    if suffix == ".csv":
        with target.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        if not rows:
            raise ValueError(f"CSV fixture must contain at least one data row: {target}")
        parsed: list[dict[str, Any]] = []
        for row in rows:
            item: dict[str, Any] = dict(row)
            for int_field in ("days_active", "rating"):
                if int_field in item and item[int_field] not in (None, ""):
                    item[int_field] = int(item[int_field])
            parsed.append(item)
        return parsed

    raise ValueError(f"Unsupported fixture format '{suffix}' for {target}; expected .json or .csv.")


def extract_app_name(app_md: str) -> str:
    """Extract the app name from brain/app.md, defaulting to 'FocusPulse'."""
    match = re.search(r"-\s*\*\*App Name:\*\*\s*(.+)", app_md)
    if match:
        return match.group(1).strip()
    return "FocusPulse"


def _infer_hook_type(text: str) -> HookType:
    lowered = text.casefold()
    if any(k in lowered for k in ("watch what happens", "one tap", "25 minutes", "starts at")):
        return "demo_first"
    if any(k in lowered for k in ("cannot", "shouldn't", "willpower", "don't trust", "myth")):
        return "contrarian"
    if any(k in lowered for k in ("free trial", "7 days", "save ", "price")):
        return "offer_led"
    if any(k in lowered for k in ("screen time", "quit ", "lost", "missed", "autopilot")):
        return "problem_agitation"
    if any(k in lowered for k in ("users", "reviews", "rated", "trusted")):
        return "social_proof"
    return "identity_callout"


def _normalize_ad_format(raw_format: Any) -> CompetitorAdFormat:
    candidate = str(raw_format or "").strip()
    if candidate in _VALID_AD_FORMATS:
        return cast(CompetitorAdFormat, candidate)
    return "ugc_video_9x16"


def _infer_severity(rating: int) -> Severity:
    if rating <= 2:
        return "high"
    if rating == 3:
        return "medium"
    return "low"


def _angle_format_for_index(idx: int, ad_format: CompetitorAdFormat) -> RecommendedAngleFormat:
    if idx == 2:
        return "uac_mixed_asset_group"
    if ad_format == "static_1x1":
        return "static_1x1"
    return "ugc_video_9x16"


def build_user_prompt(
    *,
    run_id: str,
    app_md: str,
    icp_md: str,
    skill_md: str,
    competitor_ads: list[dict[str, Any]],
    app_reviews: list[dict[str, Any]],
    brief_md: str | None = None,
) -> str:
    """Assemble the grounded user prompt for the Research Agent."""
    sections = [
        f"Run ID: {run_id}",
        "## App Context (brain/app.md)\n" + app_md.strip(),
        "## ICP Context (brain/icp.md)\n" + icp_md.strip(),
        "## Competitor Teardown Playbook (skills/competitor_teardown.md)\n" + skill_md.strip(),
    ]
    if brief_md:
        sections.append("## Sprint Brief\n" + brief_md.strip())
    sections.append(
        "## Competitor Ads JSON (cite exact source_id values)\n"
        + json.dumps(competitor_ads, indent=2)
    )
    sections.append(
        "## App Reviews JSON (cite exact source_id values)\n" + json.dumps(app_reviews, indent=2)
    )
    return "\n\n".join(sections)


def build_mock_research_pack(
    *,
    run_id: str,
    app_name: str,
    competitor_ads: list[dict[str, Any]],
    app_reviews: list[dict[str, Any]],
) -> ResearchPack:
    """Build a deterministic, strictly grounded ResearchPack from input fixtures."""
    sorted_ads = sorted(
        competitor_ads,
        key=lambda item: int(item.get("days_active", 0) or 0),
        reverse=True,
    )

    competitor_hooks: list[CompetitorHook] = []
    for ad in sorted_ads:
        hook_text = str(ad.get("hook_text", "")).strip() or "Concrete product demo opening"
        body_copy = str(ad.get("body_copy", "")).strip() or "Focused mobile session promise"
        competitor_hooks.append(
            CompetitorHook(
                source_id=str(ad["source_id"]),
                competitor=str(ad.get("competitor", "Unknown")),
                hook_type=_infer_hook_type(f"{hook_text} {body_copy}"),
                format=_normalize_ad_format(ad.get("format")),
                opening_hook=hook_text,
                core_promise=body_copy,
                cta=str(ad.get("cta", "Try Free")).strip() or "Try Free",
                days_active=max(0, int(ad.get("days_active", 0) or 0)),
            )
        )

    # Prioritize critical/friction reviews (rating <= 3) before higher ratings
    sorted_reviews = sorted(app_reviews, key=lambda item: int(item.get("rating", 3) or 3))
    max_pains = min(4, len(sorted_reviews))
    user_pain_points: list[UserPainPoint] = []
    for idx in range(max_pains):
        review = sorted_reviews[idx]
        rating = int(review.get("rating", 3) or 3)
        title = str(review.get("title", "")).strip() or f"User friction #{idx + 1}"
        body = str(review.get("body", "")).strip() or title
        snippet = body.split(".")[0].strip() or title
        user_pain_points.append(
            UserPainPoint(
                pain_id=f"PAIN-{idx + 1:02d}",
                theme=title,
                verbatim_cue=snippet,
                supporting_source_ids=[str(review["source_id"])],
                severity=_infer_severity(rating),
            )
        )

    # Build 3–4 ranked angles pairing top longevity hooks with extracted pain points
    target_angle_count = min(4, max(3, len(competitor_hooks)))
    ranked_angles: list[RankedAngle] = []
    for idx in range(target_angle_count):
        hook = competitor_hooks[idx % len(competitor_hooks)]
        pain = user_pain_points[idx % len(user_pain_points)]
        evidence_ids = list(dict.fromkeys([hook.source_id, *pain.supporting_source_ids]))
        ranked_angles.append(
            RankedAngle(
                rank=idx + 1,
                angle_id=f"ANG-{idx + 1:02d}",
                title=f"{hook.competitor}-style {hook.hook_type} vs {pain.theme.lower()}",
                hook_type=hook.hook_type,
                format=_angle_format_for_index(idx, hook.format),
                target_pain=pain.pain_id,
                recommended_cta=hook.cta,
                rationale=(
                    f"Pairs {hook.source_id} ({hook.days_active} days active) with "
                    f"{', '.join(pain.supporting_source_ids)} to target {pain.theme.lower()}."
                ),
                evidence_source_ids=evidence_ids,
            )
        )

    long_running_count = sum(1 for h in competitor_hooks if h.days_active >= 30)
    top_angle = ranked_angles[0]
    summary_lines = [
        f"Analyzed {len(competitor_hooks)} competitor ads ({long_running_count} active >= 30 days) "
        f"and {len(app_reviews)} user reviews for {app_name}.",
        f"Extracted {len(user_pain_points)} grounded pain points and ranked "
        f"{len(ranked_angles)} test angles.",
        f"Top priority ({top_angle.angle_id}, rank 1): {top_angle.title} "
        f"using format '{top_angle.format}' backed by {', '.join(top_angle.evidence_source_ids)}.",
        "Recommend launching Meta 9:16 UGC hooks alongside a modular Google UAC asset group first.",
    ]

    return ResearchPack(
        run_id=run_id,
        app_name=app_name,
        competitor_hooks=competitor_hooks,
        user_pain_points=user_pain_points,
        ranked_angles=ranked_angles,
        summary_markdown="\n".join(summary_lines),
    )


def validate_research_grounding(
    pack: ResearchPack,
    competitor_ads: list[dict[str, Any]],
    app_reviews: list[dict[str, Any]],
) -> None:
    """Deterministically enforce 100% source_id grounding and internal referential integrity."""
    valid_ad_ids = {str(item["source_id"]) for item in competitor_ads if "source_id" in item}
    valid_review_ids = {str(item["source_id"]) for item in app_reviews if "source_id" in item}
    all_valid_ids = valid_ad_ids | valid_review_ids
    valid_pain_ids = {pain.pain_id for pain in pack.user_pain_points}

    errors: list[str] = []

    for hook in pack.competitor_hooks:
        if hook.source_id not in valid_ad_ids:
            errors.append(
                f"CompetitorHook cites unknown ad source_id '{hook.source_id}' "
                f"(valid count: {len(valid_ad_ids)})."
            )

    for pain in pack.user_pain_points:
        for sid in pain.supporting_source_ids:
            if sid not in valid_review_ids:
                errors.append(
                    f"UserPainPoint '{pain.pain_id}' cites unknown review source_id '{sid}'."
                )

    for angle in pack.ranked_angles:
        for sid in angle.evidence_source_ids:
            if sid not in all_valid_ids:
                errors.append(f"RankedAngle '{angle.angle_id}' cites unknown source_id '{sid}'.")
        if angle.target_pain not in valid_pain_ids:
            errors.append(
                f"RankedAngle '{angle.angle_id}' references missing target_pain "
                f"'{angle.target_pain}'."
            )

    expected_ranks = list(range(1, len(pack.ranked_angles) + 1))
    actual_ranks = [angle.rank for angle in pack.ranked_angles]
    if actual_ranks != expected_ranks:
        errors.append(f"RankedAngle ranks must be {expected_ranks}, got {actual_ranks}.")

    if errors:
        raise GroundingError("ResearchPack grounding validation failed: " + "; ".join(errors))


def render_research_brief_markdown(pack: ResearchPack) -> str:
    """Render a human-readable Markdown brief from a validated ResearchPack."""
    lines: list[str] = [
        f"# Research Brief — {pack.app_name}",
        "",
        f"- **Run ID:** `{pack.run_id}`",
        f"- **Competitor Hooks Analyzed:** {len(pack.competitor_hooks)}",
        f"- **User Pain Points Extracted:** {len(pack.user_pain_points)}",
        f"- **Ranked Test Angles:** {len(pack.ranked_angles)}",
        "",
        "## Executive Summary",
        pack.summary_markdown,
        "",
        "## Ranked Creative Test Angles",
    ]

    for angle in pack.ranked_angles:
        evidence = ", ".join(f"`{sid}`" for sid in angle.evidence_source_ids)
        lines.extend(
            [
                "",
                f"### #{angle.rank} `{angle.angle_id}` — {angle.title}",
                f"- **Hook Type:** `{angle.hook_type}` | **Format:** `{angle.format}` | "
                f"**Target Pain:** `{angle.target_pain}`",
                f"- **Recommended CTA:** {angle.recommended_cta}",
                f"- **Evidence Source IDs:** {evidence}",
                f"- **Rationale:** {angle.rationale}",
            ]
        )

    lines.extend(["", "## Competitor Hooks Teardown"])
    for hook in pack.competitor_hooks:
        lines.extend(
            [
                "",
                f"- **`{hook.source_id}` — {hook.competitor}** "
                f"(`{hook.format}`, `{hook.hook_type}`, {hook.days_active}d active)",
                f"  - Hook: {hook.opening_hook}",
                f"  - Promise: {hook.core_promise}",
                f"  - CTA: {hook.cta}",
            ]
        )

    lines.extend(["", "## User Pain Points"])
    for pain in pack.user_pain_points:
        sources = ", ".join(f"`{sid}`" for sid in pain.supporting_source_ids)
        lines.extend(
            [
                "",
                f"- **`{pain.pain_id}` ({pain.severity}) — {pain.theme}** ({sources})",
                f'  - Verbatim cue: "{pain.verbatim_cue}"',
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def run_research_agent(
    research_input: ResearchInput,
    *,
    settings: Settings | None = None,
    llm_client: LLMClient | None = None,
    logger: RunLogger | None = None,
    storage: RunStorage | None = None,
    prompt_path: Path | str = DEFAULT_PROMPT_PATH,
) -> tuple[ResearchPack, Path, Path]:
    """Execute Sub-Agent #1 end-to-end, enforce grounding, and write run artifacts."""
    resolved_settings = settings or get_settings()
    run_logger = logger or RunLogger(
        run_id=research_input.run_id,
        logs_dir=resolved_settings.logs_dir,
    )
    run_storage = storage or RunStorage(
        run_id=research_input.run_id,
        outputs_dir=resolved_settings.outputs_dir,
    )
    client = llm_client or LLMClient(settings=resolved_settings, logger=run_logger)

    run_logger.log_event(
        "agent_started",
        agent="01_research_agent",
        data={
            "competitor_ads_path": research_input.competitor_ads_path,
            "app_reviews_path": research_input.app_reviews_path,
            "brief_path": research_input.brief_path,
            "llm_mode": resolved_settings.llm_mode,
        },
    )

    system_prompt = Path(prompt_path).read_text(encoding="utf-8")
    app_md = Path(research_input.app_md_path).read_text(encoding="utf-8")
    icp_md = Path(research_input.icp_md_path).read_text(encoding="utf-8")
    skill_md = Path(research_input.skill_md_path).read_text(encoding="utf-8")
    brief_md = (
        Path(research_input.brief_path).read_text(encoding="utf-8")
        if research_input.brief_path
        else None
    )

    competitor_ads = load_records(research_input.competitor_ads_path)
    app_reviews = load_records(research_input.app_reviews_path)
    app_name = extract_app_name(app_md)

    user_prompt = build_user_prompt(
        run_id=research_input.run_id,
        app_md=app_md,
        icp_md=icp_md,
        skill_md=skill_md,
        competitor_ads=competitor_ads,
        app_reviews=app_reviews,
        brief_md=brief_md,
    )

    mock_payload = (
        build_mock_research_pack(
            run_id=research_input.run_id,
            app_name=app_name,
            competitor_ads=competitor_ads,
            app_reviews=app_reviews,
        )
        if resolved_settings.llm_mode == "mock"
        else None
    )

    response = client.complete_structured(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_model=ResearchPack,
        agent="01_research_agent",
        mock_response=mock_payload,
    )
    if response.parsed is None:
        raise ValueError("LLMClient returned no parsed ResearchPack.")
    pack = response.parsed

    try:
        validate_research_grounding(pack, competitor_ads, app_reviews)
    except GroundingError as exc:
        run_logger.log_event(
            "agent_failed",
            agent="01_research_agent",
            level="ERROR",
            data={"error_type": "GroundingError", "message": str(exc)},
        )
        raise

    json_path = run_storage.write_json("research_pack.json", pack)
    md_path = run_storage.write_text("research_brief.md", render_research_brief_markdown(pack))

    run_logger.log_event(
        "agent_completed",
        agent="01_research_agent",
        data={
            "competitor_hooks": len(pack.competitor_hooks),
            "user_pain_points": len(pack.user_pain_points),
            "ranked_angles": len(pack.ranked_angles),
            "research_pack_path": str(json_path),
            "research_brief_path": str(md_path),
        },
    )

    return pack, json_path, md_path
