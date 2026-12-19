"""Pydantic contracts for Sub-Agent #3: Writer Agent (03_writer_agent)."""

from __future__ import annotations

from pydantic import Field, field_validator

from src.schemas.common import (
    HYPOTHESIS_ID_PATTERN,
    NAMING_SLUG_PATTERN,
    UAC_DESCRIPTION_MAX_CHARS,
    UAC_HEADLINE_MAX_CHARS,
    BaseSchema,
    HookType,
    PlatformOS,
)
from src.schemas.critic import CriticReview
from src.schemas.research import ResearchPack


def _validate_uac_lines(lines: list[str], *, max_chars: int, label: str) -> list[str]:
    seen: set[str] = set()
    for line in lines:
        if len(line) == 0:
            raise ValueError(f"UAC {label} cannot be empty.")
        if len(line) > max_chars:
            raise ValueError(f"UAC {label} exceeds {max_chars} chars ({len(line)} chars): {line!r}")
        normalized = line.casefold()
        if normalized in seen:
            raise ValueError(f"Duplicate UAC {label} detected: {line!r}")
        seen.add(normalized)
    return lines


class WriterInput(BaseSchema):
    """Inputs supplied to the Writer Agent (supports initial draft and revision mode)."""

    run_id: str = Field(min_length=1)
    research_pack: ResearchPack
    app_md_path: str = Field(default="brain/app.md")
    icp_md_path: str = Field(default="brain/icp.md")
    taste_md_path: str = Field(default="brain/taste.md")
    learnings_md_path: str = Field(default="brain/learnings.md")
    uac_skill_path: str = Field(default="skills/uac_asset_copy.md")
    meta_skill_path: str = Field(default="skills/meta_ugc_scripts.md")
    prior_review: CriticReview | None = Field(default=None)
    revision_number: int = Field(default=0, ge=0)


class MetaUGCAd(BaseSchema):
    """Meta Reels/Feed 30-second UGC ad script and copy bundle."""

    ad_id: str = Field(min_length=1)
    hook_type: HookType
    target_angle_id: str = Field(pattern=r"^ANG-\d{2,}$")
    visual_hook_3s: str = Field(min_length=1)
    script_30s: str = Field(min_length=1)
    primary_text: str = Field(min_length=1)
    headline: str = Field(min_length=1)
    cta: str = Field(min_length=1)


class UACAssetGroup(BaseSchema):
    """Google UAC asset group enforcing 30-char headline and 90-char description limits."""

    group_id: str = Field(min_length=1)
    target_os: PlatformOS
    target_angle_id: str = Field(pattern=r"^ANG-\d{2,}$")
    headlines: list[str] = Field(min_length=2, max_length=5)
    descriptions: list[str] = Field(min_length=1, max_length=5)
    cta: str = Field(min_length=1)

    @field_validator("headlines")
    @classmethod
    def check_headlines(cls, value: list[str]) -> list[str]:
        return _validate_uac_lines(value, max_chars=UAC_HEADLINE_MAX_CHARS, label="headline")

    @field_validator("descriptions")
    @classmethod
    def check_descriptions(cls, value: list[str]) -> list[str]:
        return _validate_uac_lines(value, max_chars=UAC_DESCRIPTION_MAX_CHARS, label="description")


class CampaignCopyPack(BaseSchema):
    """Validated creative copy pack linking Meta UGC and Google UAC assets to a hypothesis."""

    run_id: str = Field(min_length=1)
    hypothesis_id: str = Field(pattern=HYPOTHESIS_ID_PATTERN)
    naming_slug: str = Field(pattern=NAMING_SLUG_PATTERN)
    revision_number: int = Field(default=0, ge=0)
    referenced_learning_ids: list[str] = Field(default_factory=list)
    meta_ugc_ads: list[MetaUGCAd] = Field(min_length=1)
    uac_asset_groups: list[UACAssetGroup] = Field(min_length=1)
