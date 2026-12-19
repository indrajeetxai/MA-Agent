"""Pydantic contracts for Sub-Agent #5: Media Agent (05_media_agent)."""

from __future__ import annotations

from pydantic import Field, model_validator

from src.schemas.common import (
    EXPECTED_DIMENSIONS_BY_RATIO,
    AspectRatio,
    BaseSchema,
    Channel,
)
from src.schemas.creative import CampaignCopyPack


class MediaInput(BaseSchema):
    """Inputs supplied to the Media Agent."""

    run_id: str = Field(min_length=1)
    copy_pack: CampaignCopyPack
    visual_style_md_path: str = Field(default="brain/visual_style.md")
    creative_specs_md_path: str = Field(default="skills/mobile_creative_specs.md")
    max_media_cost_usd: float = Field(default=5.0, ge=0.0)


class StoryboardBeat(BaseSchema):
    """Single timed beat inside a UGC video storyboard."""

    start_sec: float = Field(ge=0.0)
    end_sec: float = Field(gt=0.0)
    visual_direction: str = Field(min_length=1)
    on_screen_text: str = Field(min_length=1)
    voiceover_line: str = Field(min_length=1)

    @model_validator(mode="after")
    def check_time_range(self) -> StoryboardBeat:
        if self.end_sec <= self.start_sec:
            raise ValueError(
                f"StoryboardBeat end_sec ({self.end_sec}) must exceed start_sec ({self.start_sec})."
            )
        return self


class UGCStoryboard(BaseSchema):
    """Shot-by-shot storyboard derived from a Meta UGC script."""

    ad_id: str = Field(min_length=1)
    duration_sec: float = Field(gt=0.0)
    beats: list[StoryboardBeat] = Field(min_length=3)


class MediaAsset(BaseSchema):
    """Rendered static ad PNG with enforced aspect-ratio-to-pixel validation."""

    asset_id: str = Field(min_length=1)
    platform_target: Channel
    aspect_ratio: AspectRatio
    width_px: int = Field(gt=0)
    height_px: int = Field(gt=0)
    file_path: str = Field(min_length=1)
    file_size_bytes: int = Field(gt=0)
    safe_zone_compliant: bool = Field(default=True)
    cost_usd: float = Field(default=0.0, ge=0.0)

    @model_validator(mode="after")
    def check_exact_dimensions(self) -> MediaAsset:
        expected = EXPECTED_DIMENSIONS_BY_RATIO[self.aspect_ratio]
        actual = (self.width_px, self.height_px)
        if actual != expected:
            raise ValueError(
                f"Aspect ratio {self.aspect_ratio} requires "
                f"{expected[0]}x{expected[1]}, got {actual[0]}x{actual[1]}."
            )
        return self


class MediaManifest(BaseSchema):
    """Complete output manifest produced by the Media Agent."""

    run_id: str = Field(min_length=1)
    hypothesis_id: str = Field(min_length=1)
    assets: list[MediaAsset] = Field(min_length=1)
    storyboards: list[UGCStoryboard] = Field(default_factory=list)
    total_api_cost_usd: float = Field(default=0.0, ge=0.0)
