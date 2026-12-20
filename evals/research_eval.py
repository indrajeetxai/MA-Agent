"""Deterministic eval harness for Sub-Agent #1: Research Agent grounding & quality."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from src.agents.research.agent import load_records, run_research_agent
from src.core.config import Settings
from src.schemas.research import ResearchInput, ResearchPack


class ResearchEvalResult(BaseModel):
    """Structured grading output for a ResearchPack evaluation."""

    passed: bool
    total_citations: int = Field(ge=0)
    valid_citations: int = Field(ge=0)
    grounding_rate: float = Field(ge=0.0, le=1.0)
    hallucinated_source_ids: list[str] = Field(default_factory=list)
    checks: dict[str, bool] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)


def grade_research_pack(
    pack: ResearchPack,
    competitor_ads: list[dict[str, Any]],
    app_reviews: list[dict[str, Any]],
) -> ResearchEvalResult:
    """Grade source_id grounding, link integrity, schema completeness, and longevity bias."""
    valid_ad_ids = {str(item["source_id"]) for item in competitor_ads if "source_id" in item}
    valid_review_ids = {str(item["source_id"]) for item in app_reviews if "source_id" in item}
    all_valid_ids = valid_ad_ids | valid_review_ids
    valid_pain_ids = {pain.pain_id for pain in pack.user_pain_points}
    long_running_ad_ids = {
        str(item["source_id"])
        for item in competitor_ads
        if "source_id" in item and int(item.get("days_active", 0) or 0) >= 30
    }

    total_citations = 0
    valid_citations = 0
    hallucinated: list[str] = []
    errors: list[str] = []

    for hook in pack.competitor_hooks:
        total_citations += 1
        if hook.source_id in valid_ad_ids:
            valid_citations += 1
        else:
            hallucinated.append(hook.source_id)
            errors.append(f"Unknown competitor ad source_id: {hook.source_id}")

    for pain in pack.user_pain_points:
        for sid in pain.supporting_source_ids:
            total_citations += 1
            if sid in valid_review_ids:
                valid_citations += 1
            else:
                hallucinated.append(sid)
                errors.append(f"Unknown review source_id in {pain.pain_id}: {sid}")

    for angle in pack.ranked_angles:
        for sid in angle.evidence_source_ids:
            total_citations += 1
            if sid in all_valid_ids:
                valid_citations += 1
            else:
                hallucinated.append(sid)
                errors.append(f"Unknown evidence source_id in {angle.angle_id}: {sid}")

    hallucinated_unique = list(dict.fromkeys(hallucinated))
    grounding_rate = valid_citations / total_citations if total_citations else 0.0

    valid_target_pains = all(a.target_pain in valid_pain_ids for a in pack.ranked_angles)
    angles_ranked = [a.rank for a in pack.ranked_angles] == list(
        range(1, len(pack.ranked_angles) + 1)
    )
    angle_count_ok = 3 <= len(pack.ranked_angles) <= 5
    required_fields_ok = all(
        bool(a.hook_type and a.format and a.target_pain and a.recommended_cta)
        for a in pack.ranked_angles
    )
    top_angle_long_running = (
        True
        if not long_running_ad_ids
        else any(sid in long_running_ad_ids for sid in pack.ranked_angles[0].evidence_source_ids)
    )

    checks = {
        "all_source_ids_grounded": len(hallucinated_unique) == 0 and total_citations > 0,
        "valid_target_pains": valid_target_pains,
        "angles_ranked_1_to_n": angles_ranked,
        "angle_count_3_to_5": angle_count_ok,
        "every_angle_has_required_fields": required_fields_ok,
        "top_angle_cites_long_running_ad": top_angle_long_running,
    }

    if not valid_target_pains:
        errors.append("One or more ranked angles reference a missing target_pain.")
    if not angles_ranked:
        errors.append("Ranked angles are not ordered strictly 1..N.")
    if not angle_count_ok:
        errors.append("Ranked angle count must be between 3 and 5.")
    if not top_angle_long_running:
        errors.append("Top-ranked angle should cite at least one ad active >= 30 days.")

    return ResearchEvalResult(
        passed=all(checks.values()),
        total_citations=total_citations,
        valid_citations=valid_citations,
        grounding_rate=grounding_rate,
        hallucinated_source_ids=hallucinated_unique,
        checks=checks,
        errors=errors,
    )


def test_research_eval_default_fixtures_100pct_grounded(tmp_path: Path) -> None:
    """Mock Research Agent output on default fixtures must achieve 100% grounding."""
    settings = Settings(
        _env_file=None,
        llm_mode="mock",
        outputs_dir=tmp_path / "outputs",
        logs_dir=tmp_path / "logs",
    )
    research_input = ResearchInput(
        run_id="eval_research_001",
        brief_path="briefs/weekly_ua_sprint.md",
    )
    pack, _, _ = run_research_agent(research_input, settings=settings)

    ads = load_records(research_input.competitor_ads_path)
    reviews = load_records(research_input.app_reviews_path)
    result = grade_research_pack(pack, ads, reviews)

    assert result.passed is True, f"Research eval failed: {result.errors}"
    assert result.grounding_rate == 1.0
    assert result.hallucinated_source_ids == []
    assert all(result.checks.values())


def test_research_eval_detects_hallucinated_source_id() -> None:
    """Eval grader must catch hallucinated competitor ad and review source_ids."""
    ads = load_records("data/fixtures/competitor_ads.json")
    reviews = load_records("data/fixtures/app_reviews.json")
    from src.agents.research.agent import build_mock_research_pack

    pack = build_mock_research_pack(
        run_id="eval_research_bad",
        app_name="FocusPulse",
        competitor_ads=ads,
        app_reviews=reviews,
    )
    mutated = pack.model_copy(deep=True)
    mutated.competitor_hooks[0].source_id = "AD-999"
    mutated.user_pain_points[0].supporting_source_ids.append("REV-999")

    result = grade_research_pack(mutated, ads, reviews)

    assert result.passed is False
    assert result.grounding_rate < 1.0
    assert "AD-999" in result.hallucinated_source_ids
    assert "REV-999" in result.hallucinated_source_ids
    assert result.checks["all_source_ids_grounded"] is False
