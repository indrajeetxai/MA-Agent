"""Pydantic contracts for Sub-Agent #6: Publisher Agent (06_publisher_agent)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from src.schemas.common import (
    DEFAULT_MAX_DAILY_BUDGET_USD,
    HYPOTHESIS_ID_PATTERN,
    NAMING_SLUG_PATTERN,
    UAC_DESCRIPTION_MAX_CHARS,
    UAC_HEADLINE_MAX_CHARS,
    BaseSchema,
    PublishMode,
)
from src.schemas.creative import CampaignCopyPack, _validate_uac_lines
from src.schemas.media import MediaManifest


class PublisherInput(BaseSchema):
    """Inputs supplied to the Publisher Agent (requires human approval token)."""

    run_id: str = Field(min_length=1)
    copy_pack: CampaignCopyPack
    media_manifest: MediaManifest
    human_approval_token: str = Field(min_length=8)
    daily_budget_usd: float = Field(gt=0.0, le=DEFAULT_MAX_DAILY_BUDGET_USD)
    previous_daily_budget_usd: float | None = Field(default=None, gt=0.0)
    publish_mode: PublishMode = Field(default="mock")
    guardrails_md_path: str = Field(default="skills/campaign_naming_and_guardrails.md")


class MetaCampaignPayload(BaseSchema):
    """Validated Meta Marketing API campaign draft strictly locked to PAUSED."""

    campaign_name: str = Field(min_length=1)
    hypothesis_id: str = Field(pattern=HYPOTHESIS_ID_PATTERN)
    naming_slug: str = Field(pattern=NAMING_SLUG_PATTERN)
    objective: Literal["OUTCOME_APP_PROMOTION"] = "OUTCOME_APP_PROMOTION"
    status: Literal["PAUSED"] = "PAUSED"
    adset_status: Literal["PAUSED"] = "PAUSED"
    ad_status: Literal["PAUSED"] = "PAUSED"
    daily_budget_usd: float = Field(gt=0.0, le=DEFAULT_MAX_DAILY_BUDGET_USD)
    geo_countries: list[str] = Field(min_length=1)
    app_id: str = Field(min_length=1)
    asset_paths: list[str] = Field(min_length=1)


class GoogleUACPayload(BaseSchema):
    """Validated Google Ads UAC payload encoding immutable API constraints and PAUSED lock."""

    campaign_name: str = Field(min_length=1)
    hypothesis_id: str = Field(pattern=HYPOTHESIS_ID_PATTERN)
    naming_slug: str = Field(pattern=NAMING_SLUG_PATTERN)
    status: Literal["PAUSED"] = "PAUSED"
    advertising_channel_type: Literal["MULTI_CHANNEL"] = "MULTI_CHANNEL"
    advertising_channel_sub_type: Literal["APP_CAMPAIGN"] = "APP_CAMPAIGN"
    explicitly_shared_budget: Literal[False] = False
    contains_eu_political_advertising: Literal["DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING"] = (
        "DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING"
    )
    app_id: str = Field(min_length=1)
    app_store: Literal["APPLE_APP_STORE", "GOOGLE_APP_STORE"]
    daily_budget_usd: float = Field(gt=0.0, le=DEFAULT_MAX_DAILY_BUDGET_USD)
    headlines: list[str] = Field(min_length=2, max_length=5)
    descriptions: list[str] = Field(min_length=1, max_length=5)

    @field_validator("headlines")
    @classmethod
    def check_headlines(cls, value: list[str]) -> list[str]:
        return _validate_uac_lines(value, max_chars=UAC_HEADLINE_MAX_CHARS, label="headline")

    @field_validator("descriptions")
    @classmethod
    def check_descriptions(cls, value: list[str]) -> list[str]:
        return _validate_uac_lines(value, max_chars=UAC_DESCRIPTION_MAX_CHARS, label="description")


class StagedCampaignReceipt(BaseSchema):
    """Audit receipt returned after staging PAUSED campaign drafts."""

    run_id: str = Field(min_length=1)
    publish_mode: PublishMode
    meta_payload: MetaCampaignPayload
    uac_payload: GoogleUACPayload
    validation_passed: bool
    staged_ids: dict[str, str] = Field(min_length=1)
    audit_timestamp: str = Field(min_length=1)
