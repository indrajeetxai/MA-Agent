"""Unit tests for CP-02: Brain OS files, synthetic fixtures, and shared Pydantic schemas."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.schemas import (
    AnalyticsInput,
    AnalyticsReport,
    AnomalyFinding,
    CampaignCopyPack,
    CampaignMetrics,
    CompetitorHook,
    CriticInput,
    CriticReview,
    FatiguedCreative,
    GoogleUACPayload,
    MediaAsset,
    MediaInput,
    MediaManifest,
    MetaCampaignPayload,
    MetaUGCAd,
    ProposedLearning,
    PublisherInput,
    RankedAngle,
    ResearchInput,
    ResearchPack,
    StagedCampaignReceipt,
    StoryboardBeat,
    TasteCheck,
    UACAssetGroup,
    UGCStoryboard,
    UserPainPoint,
    WriterInput,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _sample_research_pack() -> ResearchPack:
    return ResearchPack(
        run_id="run_cp02_test",
        app_name="FocusPulse",
        competitor_hooks=[
            CompetitorHook(
                source_id="AD-001",
                competitor="Opal",
                hook_type="demo_first",
                format="ugc_video_9x16",
                opening_hook="Thumb taps FocusPulse and dims distracting apps.",
                core_promise="Start deep work in one tap.",
                cta="Start Free Trial",
                days_active=64,
            )
        ],
        user_pain_points=[
            UserPainPoint(
                pain_id="PAIN-01",
                theme="Bloated setup flow",
                verbatim_cue="Spent 10 minutes building rules before I could start.",
                supporting_source_ids=["REV-001"],
                severity="high",
            )
        ],
        ranked_angles=[
            RankedAngle(
                rank=1,
                angle_id="ANG-01",
                title="One-tap shield vs 10-minute setup",
                hook_type="demo_first",
                format="ugc_video_9x16",
                target_pain="PAIN-01",
                recommended_cta="Try 7 Days Free",
                rationale="Combines longevity-proven AD-001 with top review pain REV-001.",
                evidence_source_ids=["AD-001", "REV-001"],
            ),
            RankedAngle(
                rank=2,
                angle_id="ANG-02",
                title="3-second pause beats willpower",
                hook_type="contrarian",
                format="ugc_video_9x16",
                target_pain="PAIN-01",
                recommended_cta="Try It Free",
                rationale="Addresses autopilot social opens backed by AD-002 and REV-004.",
                evidence_source_ids=["AD-002", "REV-004"],
            ),
            RankedAngle(
                rank=3,
                angle_id="ANG-03",
                title="Simple 25-min UAC sprint",
                hook_type="offer_led",
                format="uac_mixed_asset_group",
                target_pain="PAIN-01",
                recommended_cta="Install Now",
                rationale="Clean value prop for Search/Play UAC placements.",
                evidence_source_ids=["AD-003", "REV-010"],
            ),
        ],
        summary_markdown="Prioritize one-tap shield demos and 3-second pause hooks first.",
    )


def _sample_copy_pack() -> CampaignCopyPack:
    return CampaignCopyPack(
        run_id="run_cp02_test",
        hypothesis_id="HYP-2026W51-SHIELD-01",
        naming_slug="focuspulse_one_tap_shield_v1",
        revision_number=0,
        referenced_learning_ids=["LEARN-001"],
        meta_ugc_ads=[
            MetaUGCAd(
                ad_id="META-UGC-01",
                hook_type="demo_first",
                target_angle_id="ANG-01",
                visual_hook_3s="Thumb hovers over Instagram, taps FocusPulse shield, timer starts.",
                script_30s="If you open social apps on autopilot, watch this one-tap shield...",
                primary_text="Start a 25-minute focus block in one tap with zero setup bloat.",
                headline="Focus in One Tap",
                cta="Try Free for 7 Days",
            )
        ],
        uac_asset_groups=[
            UACAssetGroup(
                group_id="UAC-AND-01",
                target_os="android",
                target_angle_id="ANG-01",
                headlines=[
                    "Focus in 1 tap",
                    "Pause distracting apps fast",
                    "Try FocusPulse free 7 days",
                ],
                descriptions=[
                    "Shield social apps and run adaptive 25m focus blocks. Start free 7-day trial."
                ],
                cta="Install Now",
            )
        ],
    )


def _sample_media_manifest() -> MediaManifest:
    return MediaManifest(
        run_id="run_cp02_test",
        hypothesis_id="HYP-2026W51-SHIELD-01",
        assets=[
            MediaAsset(
                asset_id="AST-9X16-01",
                platform_target="meta",
                aspect_ratio="9:16",
                width_px=1080,
                height_px=1920,
                file_path="outputs/runs/run_cp02_test/media/card_9x16.png",
                file_size_bytes=48200,
                safe_zone_compliant=True,
                cost_usd=0.0,
            ),
            MediaAsset(
                asset_id="AST-1X1-01",
                platform_target="uac",
                aspect_ratio="1:1",
                width_px=1080,
                height_px=1080,
                file_path="outputs/runs/run_cp02_test/media/card_1x1.png",
                file_size_bytes=36100,
                safe_zone_compliant=True,
                cost_usd=0.0,
            ),
            MediaAsset(
                asset_id="AST-16X9-01",
                platform_target="uac",
                aspect_ratio="16:9",
                width_px=1200,
                height_px=628,
                file_path="outputs/runs/run_cp02_test/media/card_16x9.png",
                file_size_bytes=39500,
                safe_zone_compliant=True,
                cost_usd=0.0,
            ),
        ],
        storyboards=[
            UGCStoryboard(
                ad_id="META-UGC-01",
                duration_sec=30.0,
                beats=[
                    StoryboardBeat(
                        start_sec=0.0,
                        end_sec=3.0,
                        visual_direction="Hand hovers over social app icon.",
                        on_screen_text="Autopilot scroll?",
                        voiceover_line="Catch yourself opening Reels mid-task?",
                    ),
                    StoryboardBeat(
                        start_sec=3.0,
                        end_sec=15.0,
                        visual_direction="One tap activates FocusPulse shield.",
                        on_screen_text="1-tap shield",
                        voiceover_line="One tap dims distractions and starts 25:00.",
                    ),
                    StoryboardBeat(
                        start_sec=15.0,
                        end_sec=30.0,
                        visual_direction="Shows weekly focus hours card and CTA.",
                        on_screen_text="7-day free trial",
                        voiceover_line="Try FocusPulse free for 7 days.",
                    ),
                ],
            )
        ],
        total_api_cost_usd=0.0,
    )


def test_all_six_agent_schemas_round_trip_json() -> None:
    """Validate JSON round-trip serialization for all 6 agent output and input contracts."""
    research = _sample_research_pack()
    assert ResearchPack.model_validate_json(research.model_dump_json()) == research

    analytics = AnalyticsReport(
        run_id="run_cp02_test",
        period_start="2026-11-19",
        period_end="2026-12-18",
        computed_metrics=[
            CampaignMetrics(
                campaign_id="uac_android_us_inst_01",
                channel="uac",
                os="android",
                creative_id="CR-UAC-AND-01",
                window_days=30,
                spend_usd=3480.0,
                impressions=540000,
                video_3s_views=189000,
                clicks=16200,
                installs=1620,
                trials=490,
                d7_revenue_usd=1575.0,
                cpi_usd=2.15,
                cpa_trial_usd=7.10,
                d7_roas=0.45,
                hook_rate=0.35,
                ctr=0.03,
                avg_daily_installs_last_7d=54.0,
                baseline_hook_rate=0.35,
                recent_7d_hook_rate=0.35,
                hook_rate_delta_pct=0.0,
                max_24h_budget_delta_pct=0.0,
            )
        ],
        anomalies=[
            AnomalyFinding(
                anomaly_type="ios_skan_low_volume",
                campaign_id="uac_ios_us_inst_01",
                channel="uac",
                os="ios",
                severity="high",
                metric_name="avg_daily_installs_last_7d",
                observed_value=24.0,
                threshold_value=40.0,
                summary="iOS campaign below 40 installs/day SKAN threshold.",
            )
        ],
        fatigued_creatives=[
            FatiguedCreative(
                creative_id="CR-META-AND-01",
                campaign_id="meta_android_us_inst_01",
                baseline_hook_rate=0.37,
                recent_7d_hook_rate=0.17,
                relative_drop_pct=54.1,
                recommended_action="Refresh 0-3s visual hook.",
            )
        ],
        recommended_actions=["Refresh Meta Android hook."],
        proposed_learnings=[
            ProposedLearning(
                learning_id="LEARN-003",
                category="creative_fatigue",
                rule="Rotate Meta UGC 0-3s hooks once hook rate drops over 40% vs baseline.",
                evidence="meta_android_us_inst_01 dropped from 37% to 17%.",
            )
        ],
        summary_markdown="Three anomalies identified cleanly.",
    )
    assert AnalyticsReport.model_validate_json(analytics.model_dump_json()) == analytics

    copy_pack = _sample_copy_pack()
    assert CampaignCopyPack.model_validate_json(copy_pack.model_dump_json()) == copy_pack

    critic = CriticReview(
        run_id="run_cp02_test",
        hypothesis_id=copy_pack.hypothesis_id,
        status="PASS",
        deterministic_errors=[],
        taste_checks=[
            TasteCheck(
                criterion="specific_3s_hook",
                status="PASS",
                rationale="Concrete visual action shown in seconds 0-3.",
            )
        ],
        revision_instructions=[],
    )
    assert CriticReview.model_validate_json(critic.model_dump_json()) == critic

    manifest = _sample_media_manifest()
    assert MediaManifest.model_validate_json(manifest.model_dump_json()) == manifest

    receipt = StagedCampaignReceipt(
        run_id="run_cp02_test",
        publish_mode="mock",
        meta_payload=MetaCampaignPayload(
            campaign_name="meta_ios_us_inst_focuspulse_one_tap_shield_v1",
            hypothesis_id=copy_pack.hypothesis_id,
            naming_slug=copy_pack.naming_slug,
            daily_budget_usd=40.0,
            geo_countries=["US"],
            app_id="com.focuspulse.ios",
            asset_paths=[manifest.assets[0].file_path],
        ),
        uac_payload=GoogleUACPayload(
            campaign_name="uac_android_us_inst_focuspulse_one_tap_shield_v1",
            hypothesis_id=copy_pack.hypothesis_id,
            naming_slug=copy_pack.naming_slug,
            app_id="com.focuspulse.android",
            app_store="GOOGLE_APP_STORE",
            daily_budget_usd=40.0,
            headlines=copy_pack.uac_asset_groups[0].headlines,
            descriptions=copy_pack.uac_asset_groups[0].descriptions,
        ),
        validation_passed=True,
        staged_ids={"meta": "mock_meta_001", "uac": "mock_uac_001"},
        audit_timestamp="2026-12-19T20:00:00Z",
    )
    assert StagedCampaignReceipt.model_validate_json(receipt.model_dump_json()) == receipt

    # Smoke-test all input contracts instantiate and round-trip cleanly
    assert ResearchInput(run_id="r1").model_dump()["run_id"] == "r1"
    assert AnalyticsInput(run_id="r1").dry_run_memory is False
    assert WriterInput(run_id="r1", research_pack=research).revision_number == 0
    assert CriticInput(run_id="r1", copy_pack=copy_pack).copy_pack == copy_pack
    assert MediaInput(run_id="r1", copy_pack=copy_pack).max_media_cost_usd == 5.0
    pub_in = PublisherInput(
        run_id="r1",
        copy_pack=copy_pack,
        media_manifest=manifest,
        human_approval_token="appr_valid_token_01",
        daily_budget_usd=35.0,
    )
    assert pub_in.publish_mode == "mock"


def test_uac_copy_limits_and_duplicates_rejected() -> None:
    """UAC headlines >30 chars, descriptions >90 chars, and duplicates must fail."""
    with pytest.raises(ValidationError):
        UACAssetGroup(
            group_id="UAC-BAD-01",
            target_os="android",
            target_angle_id="ANG-01",
            headlines=["X" * 31, "Valid headline"],
            descriptions=["Short valid description."],
            cta="Install",
        )

    with pytest.raises(ValidationError):
        UACAssetGroup(
            group_id="UAC-BAD-02",
            target_os="ios",
            target_angle_id="ANG-01",
            headlines=["Focus fast", "Block distractions"],
            descriptions=["D" * 91],
            cta="Install",
        )

    with pytest.raises(ValidationError):
        UACAssetGroup(
            group_id="UAC-BAD-03",
            target_os="android",
            target_angle_id="ANG-01",
            headlines=["Focus Fast", "focus fast"],
            descriptions=["Short valid description."],
            cta="Install",
        )


def test_creative_naming_and_extra_fields_rejected() -> None:
    """Invalid hypothesis_id, naming_slug, or unexpected extra fields must fail."""
    base = _sample_copy_pack().model_dump()

    bad_hyp = {**base, "hypothesis_id": "bad-id"}
    with pytest.raises(ValidationError):
        CampaignCopyPack.model_validate(bad_hyp)

    bad_slug = {**base, "naming_slug": "Upper Case Slug!"}
    with pytest.raises(ValidationError):
        CampaignCopyPack.model_validate(bad_slug)

    extra_field = {**base, "unexpected_key": "nope"}
    with pytest.raises(ValidationError):
        CampaignCopyPack.model_validate(extra_field)


def test_critic_verdict_consistency_enforced() -> None:
    """CriticReview cannot PASS with errors or FAIL without revision instructions."""
    with pytest.raises(ValidationError):
        CriticReview(
            run_id="r1",
            hypothesis_id="HYP-01",
            status="PASS",
            deterministic_errors=["Headline exceeds 30 chars"],
            taste_checks=[],
            revision_instructions=[],
        )

    with pytest.raises(ValidationError):
        CriticReview(
            run_id="r1",
            hypothesis_id="HYP-01",
            status="PASS",
            deterministic_errors=[],
            taste_checks=[
                TasteCheck(criterion="no_banned_cliches", status="FAIL", rationale="Used cliché")
            ],
            revision_instructions=[],
        )

    with pytest.raises(ValidationError):
        CriticReview(
            run_id="r1",
            hypothesis_id="HYP-01",
            status="FAIL",
            deterministic_errors=["Policy violation"],
            taste_checks=[],
            revision_instructions=[],
        )


def test_media_dimensions_and_storyboard_time_range_enforced() -> None:
    """Wrong pixel dimensions or reversed storyboard timestamps must fail."""
    with pytest.raises(ValidationError):
        MediaAsset(
            asset_id="AST-BAD-01",
            platform_target="meta",
            aspect_ratio="9:16",
            width_px=1080,
            height_px=1080,  # Wrong height for 9:16
            file_path="outputs/bad.png",
            file_size_bytes=1234,
        )

    with pytest.raises(ValidationError):
        StoryboardBeat(
            start_sec=10.0,
            end_sec=5.0,
            visual_direction="Invalid order",
            on_screen_text="Bad",
            voiceover_line="Bad",
        )


def test_publisher_safety_locks_enforced() -> None:
    """ENABLED status, shared UAC budgets, budget >$50, and missing tokens must fail."""
    with pytest.raises(ValidationError):
        MetaCampaignPayload(
            campaign_name="meta_ios_us_inst_test",
            hypothesis_id="HYP-01",
            naming_slug="test_slug",
            status="ENABLED",  # type: ignore[arg-type]
            daily_budget_usd=30.0,
            geo_countries=["US"],
            app_id="com.focuspulse.ios",
            asset_paths=["outputs/a.png"],
        )

    with pytest.raises(ValidationError):
        GoogleUACPayload(
            campaign_name="uac_android_us_inst_test",
            hypothesis_id="HYP-01",
            naming_slug="test_slug",
            status="ENABLED",  # type: ignore[arg-type]
            app_id="com.focuspulse.android",
            app_store="GOOGLE_APP_STORE",
            daily_budget_usd=30.0,
            headlines=["Focus fast", "Block distractions"],
            descriptions=["Simple focus sessions."],
        )

    with pytest.raises(ValidationError):
        GoogleUACPayload(
            campaign_name="uac_android_us_inst_test",
            hypothesis_id="HYP-01",
            naming_slug="test_slug",
            explicitly_shared_budget=True,  # type: ignore[arg-type]
            app_id="com.focuspulse.android",
            app_store="GOOGLE_APP_STORE",
            daily_budget_usd=30.0,
            headlines=["Focus fast", "Block distractions"],
            descriptions=["Simple focus sessions."],
        )

    with pytest.raises(ValidationError):
        GoogleUACPayload(
            campaign_name="uac_android_us_inst_test",
            hypothesis_id="HYP-01",
            naming_slug="test_slug",
            advertising_channel_type="SEARCH",  # type: ignore[arg-type]
            app_id="com.focuspulse.android",
            app_store="GOOGLE_APP_STORE",
            daily_budget_usd=30.0,
            headlines=["Focus fast", "Block distractions"],
            descriptions=["Simple focus sessions."],
        )

    with pytest.raises(ValidationError):
        GoogleUACPayload(
            campaign_name="uac_android_us_inst_test",
            hypothesis_id="HYP-01",
            naming_slug="test_slug",
            app_id="com.focuspulse.android",
            app_store="GOOGLE_APP_STORE",
            daily_budget_usd=75.0,  # Exceeds $50 cap
            headlines=["Focus fast", "Block distractions"],
            descriptions=["Simple focus sessions."],
        )

    with pytest.raises(ValidationError):
        PublisherInput(
            run_id="r1",
            copy_pack=_sample_copy_pack(),
            media_manifest=_sample_media_manifest(),
            human_approval_token="",  # Missing approval token
            daily_budget_usd=30.0,
        )


def test_brain_os_brief_and_skills_files_exist_and_nonempty() -> None:
    """Confirm all required CP-02 Markdown OS files exist and contain content."""
    required = [
        "brain/app.md",
        "brain/icp.md",
        "brain/taste.md",
        "brain/policy_rules.md",
        "brain/visual_style.md",
        "brain/learnings.md",
        "briefs/weekly_ua_sprint.md",
        "skills/competitor_teardown.md",
        "skills/ua_diagnostics.md",
        "skills/uac_asset_copy.md",
        "skills/meta_ugc_scripts.md",
        "skills/mobile_creative_specs.md",
        "skills/campaign_naming_and_guardrails.md",
    ]
    for rel in required:
        path = REPO_ROOT / rel
        assert path.exists(), f"Missing required file: {rel}"
        assert len(path.read_text(encoding="utf-8").strip()) > 100, f"File too short: {rel}"


def test_fixtures_load_and_seed_all_three_anomalies() -> None:
    """Verify JSON fixtures and verify all 3 mathematical anomalies in mock_campaigns.csv."""
    ads = json.loads((REPO_ROOT / "data/fixtures/competitor_ads.json").read_text(encoding="utf-8"))
    assert len(ads) == 8
    ad_ids = [ad["source_id"] for ad in ads]
    assert len(set(ad_ids)) == 8
    assert sum(1 for ad in ads if ad["days_active"] >= 30) >= 4

    reviews = json.loads((REPO_ROOT / "data/fixtures/app_reviews.json").read_text(encoding="utf-8"))
    assert len(reviews) == 10
    rev_ids = [rev["source_id"] for rev in reviews]
    assert len(set(rev_ids)) == 10
    assert {rev["store"] for rev in reviews} == {"ios", "android"}

    csv_path = REPO_ROOT / "data/fixtures/mock_campaigns.csv"
    with csv_path.open("r", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    assert len(rows) == 120
    assert {r["channel"] for r in rows} == {"meta", "uac"}
    assert {r["os"] for r in rows} == {"ios", "android"}

    by_campaign: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_campaign[row["campaign_id"]].append(row)
    for items in by_campaign.values():
        items.sort(key=lambda r: r["date"])
        assert len(items) == 30

    # Anomaly 1: iOS SKAN low volume (<40 installs/day in last 7 days) on uac_ios_us_inst_01
    ios_uac_last7 = by_campaign["uac_ios_us_inst_01"][-7:]
    avg_ios_uac_installs = sum(int(r["installs"]) for r in ios_uac_last7) / 7.0
    assert avg_ios_uac_installs < 40.0

    # Anomaly 2: Hook-rate fatigue (>40% drop vs baseline) on meta_android_us_inst_01
    meta_and = by_campaign["meta_android_us_inst_01"]
    baseline_hook = sum(int(r["video_3s_views"]) for r in meta_and[:15]) / sum(
        int(r["impressions"]) for r in meta_and[:15]
    )
    recent_hook = sum(int(r["video_3s_views"]) for r in meta_and[-7:]) / sum(
        int(r["impressions"]) for r in meta_and[-7:]
    )
    relative_drop = (baseline_hook - recent_hook) / baseline_hook
    assert relative_drop > 0.40

    # Anomaly 3: >20% 24h budget shock on meta_ios_us_inst_01
    meta_ios = by_campaign["meta_ios_us_inst_01"]
    max_delta = 0.0
    for prev, curr in zip(meta_ios, meta_ios[1:], strict=False):
        b_prev = float(prev["daily_budget_usd"])
        b_curr = float(curr["daily_budget_usd"])
        max_delta = max(max_delta, abs(b_curr - b_prev) / b_prev)
    assert max_delta > 0.20

    # Control campaign stays healthy (no SKAN issue, no hook fatigue, no budget shock)
    ctrl_meta_ios_last7 = meta_ios[-7:]
    assert sum(int(r["installs"]) for r in ctrl_meta_ios_last7) / 7.0 >= 40.0
