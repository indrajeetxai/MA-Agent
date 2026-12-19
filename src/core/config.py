"""Typed application configuration backed by environment variables and .env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings with safe-by-default offline and spend guardrails."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Core execution mode & cost guardrails
    llm_mode: Literal["mock", "live"] = Field(
        default="mock",
        description="LLM execution mode. Defaults to 'mock' for $0 deterministic testing.",
    )
    llm_model_default: str = Field(
        default="gpt-4o-mini",
        description="Default model for execution sub-agents.",
    )
    llm_model_critic: str = Field(
        default="claude-3-5-sonnet-latest",
        description="Independent model family for Critic LLM-as-a-Judge evaluation.",
    )
    max_run_cost_usd: float = Field(
        default=2.0,
        ge=0.0,
        description="Hard ceiling for cumulative LLM spend in a single run.",
    )

    # Publisher safety locks
    publish_mode: Literal["mock", "sandbox", "live_paused"] = Field(
        default="mock",
        description="Publisher execution mode. Defaults to 'mock'.",
    )
    max_daily_budget_usd: float = Field(
        default=50.0,
        gt=0.0,
        description="Hard daily campaign budget ceiling in USD.",
    )

    # Media & RAG feature flags
    enable_paid_media_apis: bool = Field(
        default=False,
        description="Enable optional paid image/TTS APIs in Media Agent.",
    )
    max_media_cost_usd: float = Field(
        default=5.0,
        ge=0.0,
        description="Hard cost cap for paid media API calls.",
    )
    enable_rag: bool = Field(
        default=False,
        description="Enable optional local semantic retrieval (CP-12).",
    )

    # Logging & paths
    log_level: str = Field(default="INFO")
    logs_dir: Path = Field(default=Path("logs"))
    outputs_dir: Path = Field(default=Path("outputs"))

    # Optional provider credentials (never required in mock mode)
    openai_api_key: str | None = Field(default=None)
    anthropic_api_key: str | None = Field(default=None)
    gemini_api_key: str | None = Field(default=None)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
