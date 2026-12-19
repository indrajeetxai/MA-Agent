"""Unified LLM gateway with mock mode, tenacity retries, and run cost-cap enforcement."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import Any, TypeVar

import litellm
from pydantic import BaseModel, Field
from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.core.config import Settings
from src.core.logging import RunLogger

T = TypeVar("T", bound=BaseModel)


class BudgetExceededError(RuntimeError):
    """Raised when an LLM call would breach or has breached MAX_RUN_COST_USD."""


class TransientLLMError(RuntimeError):
    """Retryable transient error raised by LLM providers or simulated faults."""


class LLMResponse[T: BaseModel](BaseModel):
    """Typed wrapper around an LLM completion with token and cost metadata."""

    model: str
    mode: str
    raw_text: str
    parsed: T | None = None
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    cost_usd: float = Field(default=0.0, ge=0.0)
    latency_ms: float = Field(default=0.0, ge=0.0)
    attempts: int = Field(default=1, ge=1)


# Common transient exceptions from litellm / network layers
_RETRYABLE_EXCEPTIONS: tuple[type[BaseException], ...] = (
    TransientLLMError,
    TimeoutError,
    ConnectionError,
    litellm.RateLimitError,
    litellm.Timeout,
    litellm.ServiceUnavailableError,
    litellm.APIConnectionError,
)


class LLMClient:
    """Framework-agnostic LLM client with deterministic mock mode and cost guardrails."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        logger: RunLogger | None = None,
        max_attempts: int = 3,
        retry_min_wait_s: float = 0.05,
        retry_max_wait_s: float = 2.0,
        completion_fn: Callable[..., Any] | None = None,
    ) -> None:
        self.settings = settings or Settings()
        self.logger = logger
        self.max_attempts = max_attempts
        self.retry_min_wait_s = retry_min_wait_s
        self.retry_max_wait_s = retry_max_wait_s
        self._completion_fn = completion_fn or litellm.completion
        self.total_cost_usd: float = 0.0
        self.total_prompt_tokens: int = 0
        self.total_completion_tokens: int = 0

    def _check_budget(self, projected_cost_usd: float = 0.0) -> None:
        projected_total = self.total_cost_usd + projected_cost_usd
        if projected_total > self.settings.max_run_cost_usd:
            raise BudgetExceededError(
                f"Run LLM cost ${projected_total:.4f} exceeds cap "
                f"${self.settings.max_run_cost_usd:.4f}"
            )

    def complete_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        model: str | None = None,
        agent: str = "core",
        temperature: float = 0.2,
        mock_response: T | dict[str, Any] | Callable[[], T | dict[str, Any]] | None = None,
        simulated_cost_usd: float = 0.0,
    ) -> LLMResponse[T]:
        """Execute a structured JSON completion validated against a Pydantic model."""
        selected_model = model or self.settings.llm_model_default
        self._check_budget(projected_cost_usd=simulated_cost_usd)

        attempts = 0
        started = time.perf_counter()

        retrying = Retrying(
            stop=stop_after_attempt(self.max_attempts),
            wait=wait_exponential(
                multiplier=self.retry_min_wait_s,
                min=self.retry_min_wait_s,
                max=self.retry_max_wait_s,
            ),
            retry=retry_if_exception_type(_RETRYABLE_EXCEPTIONS),
            reraise=True,
        )

        raw_text = ""
        prompt_tokens = 0
        completion_tokens = 0
        call_cost_usd = 0.0

        for attempt in retrying:
            with attempt:
                attempts = attempt.retry_state.attempt_number
                if self.settings.llm_mode == "mock":
                    raw_text = self._resolve_mock_payload(
                        response_model=response_model,
                        mock_response=mock_response,
                    )
                    prompt_tokens = max(1, len(system_prompt.split()) + len(user_prompt.split()))
                    completion_tokens = max(1, len(raw_text.split()))
                    call_cost_usd = simulated_cost_usd
                else:
                    raw_text, prompt_tokens, completion_tokens, call_cost_usd = self._call_live_llm(
                        model=selected_model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        temperature=temperature,
                    )

        latency_ms = (time.perf_counter() - started) * 1000.0
        self._check_budget(projected_cost_usd=call_cost_usd)

        parsed = response_model.model_validate_json(raw_text)

        self.total_cost_usd += call_cost_usd
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens

        result = LLMResponse[response_model](  # type: ignore[valid-type]
            model=selected_model,
            mode=self.settings.llm_mode,
            raw_text=raw_text,
            parsed=parsed,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=call_cost_usd,
            latency_ms=round(latency_ms, 2),
            attempts=attempts,
        )

        if self.logger is not None:
            self.logger.log_event(
                "llm_completion",
                agent=agent,
                data={
                    "model": selected_model,
                    "mode": self.settings.llm_mode,
                    "response_model": response_model.__name__,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_usd": call_cost_usd,
                    "cumulative_cost_usd": round(self.total_cost_usd, 6),
                    "latency_ms": result.latency_ms,
                    "attempts": attempts,
                },
            )

        return result

    def _resolve_mock_payload(
        self,
        *,
        response_model: type[T],
        mock_response: T | dict[str, Any] | Callable[[], T | dict[str, Any]] | None,
    ) -> str:
        if mock_response is None:
            raise ValueError(
                f"LLM_MODE=mock requires 'mock_response' for {response_model.__name__}."
            )
        resolved = mock_response() if callable(mock_response) else mock_response
        if isinstance(resolved, BaseModel):
            return resolved.model_dump_json()
        if isinstance(resolved, dict):
            return json.dumps(resolved)
        raise TypeError(
            f"Unsupported mock_response type {type(resolved).__name__}; expected BaseModel or dict."
        )

    def _call_live_llm(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
    ) -> tuple[str, int, int, float]:
        response = self._completion_fn(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        usage = getattr(response, "usage", None)
        prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
        try:
            cost_usd = float(litellm.completion_cost(completion_response=response))
        except Exception:
            cost_usd = 0.0
        return content, prompt_tokens, completion_tokens, cost_usd
