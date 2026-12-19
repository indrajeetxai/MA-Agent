"""Pydantic contracts for Sub-Agent #1: Research Agent (01_research_agent)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from src.schemas.common import BaseSchema, HookType, Severity

CompetitorAdFormat = Literal[
    "ugc_video_9x16",
    "static_1x1",
    "motion_graphic",
    "playable",
    "carousel",
]

RecommendedAngleFormat = Literal[
    "ugc_video_9x16",
    "static_1x1",
    "uac_mixed_asset_group",
]


class ResearchInput(BaseSchema):
    """Inputs supplied to the standalone Research Agent."""

    run_id: str = Field(min_length=1)
    app_md_path: str = Field(default="brain/app.md")
    icp_md_path: str = Field(default="brain/icp.md")
    skill_md_path: str = Field(default="skills/competitor_teardown.md")
    competitor_ads_path: str = Field(default="data/fixtures/competitor_ads.json")
    app_reviews_path: str = Field(default="data/fixtures/app_reviews.json")
    brief_path: str | None = Field(default=None)


class CompetitorHook(BaseSchema):
    """A single competitor ad teardown grounded to an exact fixture source_id."""

    source_id: str = Field(min_length=1)
    competitor: str = Field(min_length=1)
    hook_type: HookType
    format: CompetitorAdFormat
    opening_hook: str = Field(min_length=1)
    core_promise: str = Field(min_length=1)
    cta: str = Field(min_length=1)
    days_active: int = Field(ge=0)


class UserPainPoint(BaseSchema):
    """A recurring user frustration backed by real app review source_ids."""

    pain_id: str = Field(pattern=r"^PAIN-\d{2,}$")
    theme: str = Field(min_length=1)
    verbatim_cue: str = Field(min_length=1)
    supporting_source_ids: list[str] = Field(min_length=1)
    severity: Severity


class RankedAngle(BaseSchema):
    """A prioritized creative test angle derived from hooks and user pains."""

    rank: int = Field(ge=1, le=5)
    angle_id: str = Field(pattern=r"^ANG-\d{2,}$")
    title: str = Field(min_length=1)
    hook_type: HookType
    format: RecommendedAngleFormat
    target_pain: str = Field(pattern=r"^PAIN-\d{2,}$")
    recommended_cta: str = Field(min_length=1)
    rationale: str = Field(min_length=1)
    evidence_source_ids: list[str] = Field(min_length=1)


class ResearchPack(BaseSchema):
    """Validated output contract matching prompts/01_research_agent.md."""

    run_id: str = Field(min_length=1)
    app_name: str = Field(min_length=1)
    competitor_hooks: list[CompetitorHook] = Field(min_length=1)
    user_pain_points: list[UserPainPoint] = Field(min_length=1)
    ranked_angles: list[RankedAngle] = Field(min_length=3, max_length=5)
    summary_markdown: str = Field(min_length=1)
