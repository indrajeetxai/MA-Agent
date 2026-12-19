"""Shared constants, type aliases, and strict base schema for all agent contracts."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

# Shared literal taxonomies
Channel = Literal["meta", "uac"]
PlatformOS = Literal["ios", "android"]
HookType = Literal[
    "problem_agitation",
    "social_proof",
    "contrarian",
    "demo_first",
    "offer_led",
    "identity_callout",
]
Severity = Literal["high", "medium", "low"]
ReviewStatus = Literal["PASS", "FAIL"]
PublishMode = Literal["mock", "sandbox", "live_paused"]
AspectRatio = Literal["9:16", "1:1", "16:9"]

# Naming & spec constants enforced deterministically
HYPOTHESIS_ID_PATTERN = r"^HYP-[A-Z0-9]+(?:-[A-Z0-9]+)*$"
NAMING_SLUG_PATTERN = r"^[a-z0-9]+(?:_[a-z0-9]+)*$"
UAC_HEADLINE_MAX_CHARS = 30
UAC_DESCRIPTION_MAX_CHARS = 90
DEFAULT_MAX_DAILY_BUDGET_USD = 50.0
MAX_BUDGET_DELTA_PCT = 0.20

EXPECTED_DIMENSIONS_BY_RATIO: dict[str, tuple[int, int]] = {
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "16:9": (1200, 628),
}


class BaseSchema(BaseModel):
    """Strict Pydantic v2 base model forbidding unknown fields and trimming whitespace."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
