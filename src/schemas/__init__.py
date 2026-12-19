"""Shared Pydantic v2 input/output contracts for all Paid UA sub-agents."""

from src.schemas.analytics import (
    AnalyticsInput,
    AnalyticsReport,
    AnomalyFinding,
    CampaignMetrics,
    FatiguedCreative,
    ProposedLearning,
)
from src.schemas.common import (
    DEFAULT_MAX_DAILY_BUDGET_USD,
    EXPECTED_DIMENSIONS_BY_RATIO,
    HYPOTHESIS_ID_PATTERN,
    MAX_BUDGET_DELTA_PCT,
    NAMING_SLUG_PATTERN,
    UAC_DESCRIPTION_MAX_CHARS,
    UAC_HEADLINE_MAX_CHARS,
    AspectRatio,
    BaseSchema,
    Channel,
    HookType,
    PlatformOS,
    PublishMode,
    ReviewStatus,
    Severity,
)
from src.schemas.creative import (
    CampaignCopyPack,
    MetaUGCAd,
    UACAssetGroup,
    WriterInput,
)
from src.schemas.critic import (
    CriticInput,
    CriticReview,
    TasteCheck,
)
from src.schemas.media import (
    MediaAsset,
    MediaInput,
    MediaManifest,
    StoryboardBeat,
    UGCStoryboard,
)
from src.schemas.publisher import (
    GoogleUACPayload,
    MetaCampaignPayload,
    PublisherInput,
    StagedCampaignReceipt,
)
from src.schemas.research import (
    CompetitorHook,
    RankedAngle,
    ResearchInput,
    ResearchPack,
    UserPainPoint,
)

# Resolve forward references for models using TYPE_CHECKING imports
CriticInput.model_rebuild()
WriterInput.model_rebuild()

__all__ = [
    "DEFAULT_MAX_DAILY_BUDGET_USD",
    "EXPECTED_DIMENSIONS_BY_RATIO",
    "HYPOTHESIS_ID_PATTERN",
    "MAX_BUDGET_DELTA_PCT",
    "NAMING_SLUG_PATTERN",
    "UAC_DESCRIPTION_MAX_CHARS",
    "UAC_HEADLINE_MAX_CHARS",
    "AnalyticsInput",
    "AnalyticsReport",
    "AnomalyFinding",
    "AspectRatio",
    "BaseSchema",
    "CampaignCopyPack",
    "CampaignMetrics",
    "Channel",
    "CompetitorHook",
    "CriticInput",
    "CriticReview",
    "FatiguedCreative",
    "GoogleUACPayload",
    "HookType",
    "MediaAsset",
    "MediaInput",
    "MediaManifest",
    "MetaCampaignPayload",
    "MetaUGCAd",
    "PlatformOS",
    "ProposedLearning",
    "PublishMode",
    "PublisherInput",
    "RankedAngle",
    "ResearchInput",
    "ResearchPack",
    "ReviewStatus",
    "Severity",
    "StagedCampaignReceipt",
    "StoryboardBeat",
    "TasteCheck",
    "UACAssetGroup",
    "UGCStoryboard",
    "UserPainPoint",
    "WriterInput",
]
