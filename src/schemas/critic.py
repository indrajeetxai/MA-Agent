"""Pydantic contracts for Sub-Agent #4: Critic Agent (04_critic_agent)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field, model_validator

from src.schemas.common import BaseSchema, ReviewStatus

if TYPE_CHECKING:
    from src.schemas.creative import CampaignCopyPack


class TasteCheck(BaseSchema):
    """Single binary PASS/FAIL criterion graded by the independent LLM judge."""

    criterion: str = Field(min_length=1)
    status: ReviewStatus
    rationale: str = Field(min_length=1)


class CriticReview(BaseSchema):
    """Combined deterministic + LLM-as-a-Judge gatekeeper verdict."""

    run_id: str = Field(min_length=1)
    hypothesis_id: str = Field(min_length=1)
    status: ReviewStatus
    deterministic_errors: list[str] = Field(default_factory=list)
    taste_checks: list[TasteCheck] = Field(default_factory=list)
    revision_instructions: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def enforce_verdict_consistency(self) -> CriticReview:
        has_taste_failure = any(check.status == "FAIL" for check in self.taste_checks)
        has_failure = bool(self.deterministic_errors) or has_taste_failure

        if has_failure and self.status == "PASS":
            raise ValueError(
                "CriticReview cannot be PASS when deterministic_errors or failing "
                "taste_checks exist."
            )
        if self.status == "FAIL" and not self.revision_instructions:
            raise ValueError(
                "CriticReview with status='FAIL' must include non-empty revision_instructions."
            )
        return self


class CriticInput(BaseSchema):
    """Inputs supplied to the standalone Critic Agent."""

    run_id: str = Field(min_length=1)
    copy_pack: CampaignCopyPack
    taste_md_path: str = Field(default="brain/taste.md")
    policy_rules_md_path: str = Field(default="brain/policy_rules.md")
