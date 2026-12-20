"""Deterministic pandas metrics & anomaly detection engine for 02_analyst_agent."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

import pandas as pd

from src.schemas.analytics import AnomalyFinding, CampaignMetrics, FatiguedCreative
from src.schemas.common import Channel, PlatformOS, Severity

SKAN_MIN_DAILY_INSTALLS = 40.0
HOOK_FATIGUE_DROP_THRESHOLD_PCT = 40.0
BUDGET_SHOCK_THRESHOLD_PCT = 20.0
RECENT_WINDOW_DAYS = 7

REQUIRED_COLUMNS: frozenset[str] = frozenset(
    {
        "date",
        "channel",
        "os",
        "campaign_id",
        "campaign_name",
        "creative_id",
        "daily_budget_usd",
        "spend_usd",
        "impressions",
        "video_3s_views",
        "clicks",
        "installs",
        "trials",
        "d7_revenue_usd",
    }
)


@dataclass(frozen=True)
class MetricsSnapshot:
    """Deterministic aggregate output produced by pandas before any LLM call."""

    period_start: str
    period_end: str
    computed_metrics: list[CampaignMetrics]
    anomalies: list[AnomalyFinding]
    fatigued_creatives: list[FatiguedCreative]


def load_campaigns_dataframe(csv_path: Path | str) -> pd.DataFrame:
    """Load and validate a paid UA campaign CSV export into a typed DataFrame."""
    target = Path(csv_path)
    if not target.exists():
        raise FileNotFoundError(f"Campaign CSV fixture not found: {target}")

    df = pd.read_csv(target)
    if df.empty:
        raise ValueError(f"Campaign CSV must contain at least one row: {target}")

    missing = sorted(REQUIRED_COLUMNS - set(df.columns))
    if missing:
        raise ValueError(f"Campaign CSV is missing required columns: {missing}")

    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="raise")
    df["channel"] = df["channel"].astype(str).str.strip().str.lower()
    df["os"] = df["os"].astype(str).str.strip().str.lower()
    df["campaign_id"] = df["campaign_id"].astype(str).str.strip()
    df["creative_id"] = df["creative_id"].astype(str).str.strip()

    numeric_cols = [
        "daily_budget_usd",
        "spend_usd",
        "impressions",
        "video_3s_views",
        "clicks",
        "installs",
        "trials",
        "d7_revenue_usd",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="raise")

    return df.sort_values(["campaign_id", "date"]).reset_index(drop=True)


def _safe_ratio(numerator: float, denominator: float) -> float:
    return round(numerator / denominator, 4) if denominator > 0 else 0.0


def _compute_max_24h_budget_delta(group: pd.DataFrame) -> tuple[float, float, float, str]:
    """Return (max_delta_pct, prev_budget, curr_budget, change_date) for a sorted campaign."""
    budgets = group["daily_budget_usd"].to_list()
    dates = group["date"].dt.strftime("%Y-%m-%d").to_list()

    max_delta_pct = 0.0
    prev_val = 0.0
    curr_val = 0.0
    change_date = ""

    for idx in range(1, len(budgets)):
        prev_b = float(budgets[idx - 1])
        curr_b = float(budgets[idx])
        if prev_b <= 0:
            continue
        delta_pct = round(abs(curr_b - prev_b) / prev_b * 100.0, 2)
        if delta_pct > max_delta_pct:
            max_delta_pct = delta_pct
            prev_val = prev_b
            curr_val = curr_b
            change_date = dates[idx]

    return max_delta_pct, prev_val, curr_val, change_date


def compute_metrics_snapshot(csv_path: Path | str) -> MetricsSnapshot:
    """Deterministically compute campaign KPIs and detect the 3 mandatory UA anomalies."""
    df = load_campaigns_dataframe(csv_path)
    period_start = df["date"].min().strftime("%Y-%m-%d")
    period_end = df["date"].max().strftime("%Y-%m-%d")

    computed_metrics: list[CampaignMetrics] = []
    anomalies: list[AnomalyFinding] = []
    fatigued_creatives: list[FatiguedCreative] = []

    for campaign_id, raw_group in df.groupby("campaign_id", sort=True):
        group = raw_group.sort_values("date").reset_index(drop=True)
        channel = cast(Channel, str(group["channel"].iloc[0]))
        os_name = cast(PlatformOS, str(group["os"].iloc[0]))
        creative_id = str(group["creative_id"].iloc[-1])

        window_days = int(group["date"].nunique())
        spend_usd = round(float(group["spend_usd"].sum()), 2)
        impressions = int(group["impressions"].sum())
        video_3s_views = int(group["video_3s_views"].sum())
        clicks = int(group["clicks"].sum())
        installs = int(group["installs"].sum())
        trials = int(group["trials"].sum())
        d7_revenue_usd = round(float(group["d7_revenue_usd"].sum()), 2)

        cpi_usd = _safe_ratio(spend_usd, float(installs))
        cpa_trial_usd = _safe_ratio(spend_usd, float(trials))
        d7_roas = _safe_ratio(d7_revenue_usd, spend_usd)
        hook_rate = _safe_ratio(float(video_3s_views), float(impressions))
        ctr = _safe_ratio(float(clicks), float(impressions))

        recent_df = group.tail(RECENT_WINDOW_DAYS)
        baseline_df = group.iloc[:-RECENT_WINDOW_DAYS] if len(group) > RECENT_WINDOW_DAYS else group

        avg_daily_installs_last_7d = round(float(recent_df["installs"].mean()), 2)
        baseline_hook_rate = _safe_ratio(
            float(baseline_df["video_3s_views"].sum()),
            float(baseline_df["impressions"].sum()),
        )
        recent_7d_hook_rate = _safe_ratio(
            float(recent_df["video_3s_views"].sum()),
            float(recent_df["impressions"].sum()),
        )
        hook_rate_delta_pct = (
            round(((recent_7d_hook_rate - baseline_hook_rate) / baseline_hook_rate) * 100.0, 2)
            if baseline_hook_rate > 0
            else 0.0
        )

        max_budget_delta_pct, prev_b, curr_b, change_date = _compute_max_24h_budget_delta(group)

        metrics = CampaignMetrics(
            campaign_id=str(campaign_id),
            channel=channel,
            os=os_name,
            creative_id=creative_id,
            window_days=window_days,
            spend_usd=spend_usd,
            impressions=impressions,
            video_3s_views=video_3s_views,
            clicks=clicks,
            installs=installs,
            trials=trials,
            d7_revenue_usd=d7_revenue_usd,
            cpi_usd=cpi_usd,
            cpa_trial_usd=cpa_trial_usd,
            d7_roas=d7_roas,
            hook_rate=hook_rate,
            ctr=ctr,
            avg_daily_installs_last_7d=avg_daily_installs_last_7d,
            baseline_hook_rate=baseline_hook_rate,
            recent_7d_hook_rate=recent_7d_hook_rate,
            hook_rate_delta_pct=hook_rate_delta_pct,
            max_24h_budget_delta_pct=max_budget_delta_pct,
        )
        computed_metrics.append(metrics)

        # Anomaly 1: iOS SKAN low-volume privacy threshold (< 40 installs/day)
        if os_name == "ios" and avg_daily_installs_last_7d < SKAN_MIN_DAILY_INSTALLS:
            anomalies.append(
                AnomalyFinding(
                    anomaly_type="ios_skan_low_volume",
                    campaign_id=str(campaign_id),
                    channel=channel,
                    os=os_name,
                    severity="high",
                    metric_name="avg_daily_installs_last_7d",
                    observed_value=avg_daily_installs_last_7d,
                    threshold_value=SKAN_MIN_DAILY_INSTALLS,
                    summary=(
                        f"{campaign_id} averaged {avg_daily_installs_last_7d:.2f} installs/day "
                        f"over the last {len(recent_df)} days (below {SKAN_MIN_DAILY_INSTALLS:.0f} "
                        "iOS SKAN threshold)."
                    ),
                )
            )

        # Anomaly 2: Creative 3s hook-rate fatigue (> 40% relative drop)
        if baseline_hook_rate > 0:
            relative_drop_pct = round(
                ((baseline_hook_rate - recent_7d_hook_rate) / baseline_hook_rate) * 100.0, 2
            )
            if relative_drop_pct > HOOK_FATIGUE_DROP_THRESHOLD_PCT:
                anomalies.append(
                    AnomalyFinding(
                        anomaly_type="creative_hook_fatigue",
                        campaign_id=str(campaign_id),
                        channel=channel,
                        os=os_name,
                        severity="high",
                        metric_name="hook_rate_drop_pct",
                        observed_value=relative_drop_pct,
                        threshold_value=HOOK_FATIGUE_DROP_THRESHOLD_PCT,
                        summary=(
                            f"{creative_id} on {campaign_id} dropped {relative_drop_pct:.2f}% "
                            f"in 3s hook rate ({baseline_hook_rate:.2%} -> "
                            f"{recent_7d_hook_rate:.2%}), exceeding the "
                            f"{HOOK_FATIGUE_DROP_THRESHOLD_PCT:.0f}% fatigue threshold."
                        ),
                    )
                )
                fatigued_creatives.append(
                    FatiguedCreative(
                        creative_id=creative_id,
                        campaign_id=str(campaign_id),
                        baseline_hook_rate=baseline_hook_rate,
                        recent_7d_hook_rate=recent_7d_hook_rate,
                        relative_drop_pct=relative_drop_pct,
                        recommended_action=(
                            f"Refresh the first 0–3s visual/spoken hook for {creative_id} while "
                            "preserving the proven offer and CTA."
                        ),
                    )
                )

        # Anomaly 3: 24h budget shock (> 20% day-over-day change)
        if max_budget_delta_pct > BUDGET_SHOCK_THRESHOLD_PCT:
            severity: Severity = "high" if max_budget_delta_pct > 30.0 else "medium"
            anomalies.append(
                AnomalyFinding(
                    anomaly_type="budget_shock_24h",
                    campaign_id=str(campaign_id),
                    channel=channel,
                    os=os_name,
                    severity=severity,
                    metric_name="max_24h_budget_delta_pct",
                    observed_value=max_budget_delta_pct,
                    threshold_value=BUDGET_SHOCK_THRESHOLD_PCT,
                    summary=(
                        f"{campaign_id} shifted daily budget by {max_budget_delta_pct:.2f}% "
                        f"on {change_date} (${prev_b:.2f} -> ${curr_b:.2f}), exceeding the "
                        f"{BUDGET_SHOCK_THRESHOLD_PCT:.0f}% 24h pacing guardrail."
                    ),
                )
            )

    return MetricsSnapshot(
        period_start=period_start,
        period_end=period_end,
        computed_metrics=computed_metrics,
        anomalies=anomalies,
        fatigued_creatives=fatigued_creatives,
    )
