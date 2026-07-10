"""Server-side LLM client with cache, budget cap, and sanitized logging.

Routes through the provider registry (Claude, GLM, OpenRouter) with env or
workspace BYOK settings from llm_config_store.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from src.ai.llm_config_store import ResolvedLlmConfig, resolve_active_config
from src.ai.providers.base import ProviderConfig
from src.ai.providers.registry import get_provider, provider_rates
from src.config import settings
from src.data.db import cache_response, get_cached_response, get_today_claude_cost, log_claude_call
from src.security import cache_key_for_prompt, sanitize_log

logger = logging.getLogger(__name__)

PRICING_PLACEHOLDER = False


class BudgetExceededError(RuntimeError):
    pass


class LlmNotConfiguredError(RuntimeError):
    """Raised when no LLM provider has a valid API key."""


@dataclass(frozen=True)
class ClaudeResult:
    text: str
    tokens_used: int
    cost_est: float
    cache_hit: bool


def estimate_cost(
    tokens_used: int,
    *,
    provider_id: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
) -> float:
    input_rate, output_rate = provider_rates(provider_id)
    if input_tokens or output_tokens:
        cost = input_tokens * input_rate + output_tokens * output_rate
    else:
        cost = tokens_used * input_rate
    return round(cost, 6)


def check_budget() -> None:
    today_cost = get_today_claude_cost()
    if today_cost >= settings.max_daily_claude_cost:
        raise BudgetExceededError(
            f"Daily LLM budget of ${settings.max_daily_claude_cost:.2f} exceeded"
        )


def _require_llm_key() -> ResolvedLlmConfig:
    try:
        return resolve_active_config()
    except RuntimeError as exc:
        raise LlmNotConfiguredError(str(exc)) from exc


def call_llm(
    prompt: str,
    system: str = "",
    max_tokens: int | None = None,
    tag: str = "adhoc",
) -> ClaudeResult:
    """The ONE LLM client (v3 §1.1). Routes via provider registry."""
    resolved = _require_llm_key()
    provider = get_provider(resolved.provider_id)
    config = ProviderConfig(
        provider_id=resolved.provider_id,
        api_key=resolved.api_key,
        model=resolved.model,
        base_url=resolved.base_url,
    )

    provider_tag = f"{resolved.provider_id}:{tag}"
    key = cache_key_for_prompt(prompt, f"{system}\n#tag={provider_tag}")
    cached = get_cached_response(key)
    if cached:
        return ClaudeResult(text=cached, tokens_used=0, cost_est=0.0, cache_hit=True)

    check_budget()
    started = time.time()
    token_limit = max_tokens or settings.max_tokens
    result = provider.invoke(prompt, system=system, max_tokens=token_limit, config=config)

    tokens_used = result.input_tokens + result.output_tokens
    cost_est = estimate_cost(
        tokens_used,
        provider_id=resolved.provider_id,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
    )
    duration = time.time() - started

    cache_response(key, result.text, tokens_used)
    log_claude_call(
        prompt_hash=key,
        tokens_used=tokens_used,
        cost_est=cost_est,
        latency_ms=int(duration * 1000),
        tag=provider_tag,
    )
    logger.info(
        sanitize_log(
            f"LLM call provider={resolved.provider_id}/{resolved.model} "
            f"source={resolved.source} tag={tag} prompt={key} "
            f"tokens={tokens_used} cost={cost_est}"
        )
    )
    return ClaudeResult(
        text=result.text,
        tokens_used=tokens_used,
        cost_est=cost_est,
        cache_hit=False,
    )


def call_claude(
    prompt: str,
    system: str = "",
    max_tokens: int | None = None,
    tag: str = "adhoc",
) -> ClaudeResult:
    """Backward-compatible alias — prefer call_llm for new code."""
    return call_llm(prompt, system=system, max_tokens=max_tokens, tag=tag)