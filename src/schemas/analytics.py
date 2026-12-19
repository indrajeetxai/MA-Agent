"""Pydantic contracts for Sub-Agent #2: Analyst Agent (02_analyst_agent)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from src.schemas.common import BaseSchema, Channel, PlatformOS, Severity

AnomalyType = Literal[
    "ios_skan_low_volume",
    "creative_hook_fatigue",
    "budget_shock_24h",
]


class AnalyticsInput(BaseSchema):
    """Inputs supplied to the Analyst Agent."""

    run_id: str = Field(min_length=1)
    campaigns_csv_path: str = Field(default="data/fixtures/mock_campaigns.csv")
    app_md_path: str = Field(default="brain/app.md")
    skill_md_path: str = Field(default="skills/ua_diagnostics.md")
    learnings_md_path: str = Field(default="brain/learnings.md")
    dry_run_memory: bool = Field(default=False)


class CampaignMetrics(BaseSchema):
    """Deterministically computed campaign metrics produced by pandas."""

    campaign_id: str = Field(min_length=1)
    channel: Channel
    os: PlatformOS
    creative_id: str = Field(min_length=1)
    window_days: int = Field(ge=1)
    spend_usd: float = Field(ge=0.0)
    impressions: int = Field(ge=0)
    video_3s_views: int = Field(ge=0)
    clicks: int = Field(ge=0)
    installs: int = Field(ge=0)
    trials: int = Field(ge=0)
    d7_revenue_usd: float = Field(ge=0.0)
    cpi_usd: float = Field(ge=0.0)
    cpa_trial_usd: float = Field(ge=0.0)
    d7_roas: float = Field(ge=0.0)
    hook_rate: float = Field(ge=0.0, le=1.0)
    ctr: float = Field(ge=0.0, le=1.0)
    avg_daily_installs_last_7d: float = Field(ge=0.0)
    baseline_hook_rate: float = Field(ge=0.0, le=1.0)
    recent_7d_hook_rate: float = Field(ge=0.0, le=1.0)
    hook_rate_delta_pct: float
    max_24h_budget_delta_pct: float


class AnomalyFinding(BaseSchema):
    """A single anomaly detected by deterministic threshold checks."""

    anomaly_type: AnomalyType
    campaign_id: str = Field(min_length=1)
    channel: Channel
    os: PlatformOS
    severity: Severity
    metric_name: str = Field(min_length=1)
    observed_value: float
    threshold_value: float
    summary: str = Field(min_length=1)


class FatiguedCreative(BaseSchema):
    """Creative flagged for significant hook-rate decay."""

    creative_id: str = Field(min_length=1)
    campaign_id: str = Field(min_length=1)
    baseline_hook_rate: float = Field(ge=0.0, le=1.0)
    recent_7d_hook_rate: float = Field(ge=0.0, le=1.0)
    relative_drop_pct: float = Field(gt=0.0)
    recommended_action: str = Field(min_length=1)


class ProposedLearning(BaseSchema):
    """Structured learning candidate for idempotent append to brain/learnings.md."""

    learning_id: str = Field(pattern=r"^LEARN-\d{3,}$")
    category: str = Field(min_length=1)
    rule: str = Field(min_length=1)
    evidence: str = Field(min_length=1)


class AnalyticsReport(BaseSchema):
    """Validated output contract for the Analyst Agent."""

    run_id: str = Field(min_length=1)
    period_start: str = Field(min_length=1)
    period_end: str = Field(min_length=1)
    computed_metrics: list[CampaignMetrics] = Field(min_length=1)
    anomalies: list[AnomalyFinding] = Field(default_factory=list)
    fatigued_creatives: list[FatiguedCreative] = Field(default_factory=list)
    recommended_actions: list[str] = Field(min_length=1)
    proposed_learnings: list[ProposedLearning] = Field(default_factory=list)
    summary_markdown: str = Field(min_length=1)
