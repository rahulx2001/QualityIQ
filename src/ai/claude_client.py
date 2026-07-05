"""Server-side LLM client with cache, budget cap, and sanitized logging.

Routes to Claude (Anthropic) or GLM 5.2 (NVIDIA NIM, OpenAI-compatible) via LLM_PROVIDER.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from anthropic import Anthropic
from openai import OpenAI

from src.config import settings
from src.data.db import cache_response, get_cached_response, get_today_claude_cost, log_claude_call
from src.security import cache_key_for_prompt, sanitize_log

logger = logging.getLogger(__name__)

# Publish guard checks this — False once real per-model token rates are configured below.
PRICING_PLACEHOLDER = False

# Claude Sonnet 4.x list rates (USD per token) — update when pricing changes.
_CLAUDE_INPUT_USD_PER_TOKEN = 3.0 / 1_000_000
_CLAUDE_OUTPUT_USD_PER_TOKEN = 15.0 / 1_000_000

# GLM 5.2 via NVIDIA NIM — rough list rates for budget tracking.
_GLM_INPUT_USD_PER_TOKEN = 1.0 / 1_000_000
_GLM_OUTPUT_USD_PER_TOKEN = 3.0 / 1_000_000


class BudgetExceededError(RuntimeError):
    pass


class LlmNotConfiguredError(RuntimeError):
    """Raised when the active LLM_PROVIDER has no API key."""


@dataclass(frozen=True)
class ClaudeResult:
    text: str
    tokens_used: int
    cost_est: float
    cache_hit: bool


def _provider_rates() -> tuple[float, float]:
    if settings.llm_provider == "glm":
        return _GLM_INPUT_USD_PER_TOKEN, _GLM_OUTPUT_USD_PER_TOKEN
    return _CLAUDE_INPUT_USD_PER_TOKEN, _CLAUDE_OUTPUT_USD_PER_TOKEN


def estimate_cost(tokens_used: int, *, input_tokens: int = 0, output_tokens: int = 0) -> float:
    """Estimate spend from token counts (input/output split when available)."""
    input_rate, output_rate = _provider_rates()
    if input_tokens or output_tokens:
        cost = input_tokens * input_rate + output_tokens * output_rate
    else:
        cost = tokens_used * input_rate
    return round(cost, 6)


def check_budget() -> None:
    today_cost = get_today_claude_cost()
    if today_cost >= settings.max_daily_claude_cost:
        raise BudgetExceededError(f"Daily Claude budget of ${settings.max_daily_claude_cost:.2f} exceeded")


def _require_llm_key() -> None:
    if settings.llm_provider == "glm":
        if not settings.nvidia_api_key:
            raise LlmNotConfiguredError("NVIDIA_API_KEY is not configured")
        return
    if not settings.claude_api_key:
        raise LlmNotConfiguredError("CLAUDE_API_KEY is not configured")


def _invoke_claude(prompt: str, system: str, max_tokens: int) -> tuple[str, int, int]:
    client = Anthropic(api_key=settings.claude_api_key)
    response = client.messages.create(
        model=settings.claude_model,
        max_tokens=max_tokens,
        temperature=0,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text if response.content else ""
    input_tokens = getattr(response.usage, "input_tokens", 0) or 0
    output_tokens = getattr(response.usage, "output_tokens", 0) or 0
    return text, input_tokens, output_tokens


def _invoke_glm(prompt: str, system: str, max_tokens: int) -> tuple[str, int, int]:
    client = OpenAI(
        base_url=settings.nvidia_base_url,
        api_key=settings.nvidia_api_key,
    )
    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(
        model=settings.glm_model,
        messages=messages,
        temperature=0,
        max_tokens=max_tokens,
    )
    choice = response.choices[0] if response.choices else None
    text = (choice.message.content or "") if choice and choice.message else ""
    usage = response.usage
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0 if usage else 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0 if usage else 0
    return text, input_tokens, output_tokens


def call_llm(
    prompt: str,
    system: str = "",
    max_tokens: int | None = None,
    tag: str = "adhoc",
) -> ClaudeResult:
    """The ONE LLM client (v3 §1.1). Routes via LLM_PROVIDER (claude | glm)."""
    _require_llm_key()

    provider_tag = f"{settings.llm_provider}:{tag}"
    key = cache_key_for_prompt(prompt, f"{system}\n#tag={provider_tag}")
    cached = get_cached_response(key)
    if cached:
        return ClaudeResult(text=cached, tokens_used=0, cost_est=0.0, cache_hit=True)

    check_budget()
    started = time.time()
    token_limit = max_tokens or settings.max_tokens
    if settings.llm_provider == "glm":
        text, input_tokens, output_tokens = _invoke_glm(prompt, system, token_limit)
        provider_label = f"GLM/{settings.glm_model}"
    else:
        text, input_tokens, output_tokens = _invoke_claude(prompt, system, token_limit)
        provider_label = f"Claude/{settings.claude_model}"

    tokens_used = input_tokens + output_tokens
    cost_est = estimate_cost(tokens_used, input_tokens=input_tokens, output_tokens=output_tokens)
    duration = time.time() - started

    cache_response(key, text, tokens_used)
    log_claude_call(
        prompt_hash=key,
        tokens_used=tokens_used,
        cost_est=cost_est,
        latency_ms=int(duration * 1000),
        tag=provider_tag,
    )
    logger.info(
        sanitize_log(
            f"LLM call provider={provider_label} tag={tag} prompt={key} "
            f"tokens={tokens_used} cost={cost_est}"
        )
    )
    return ClaudeResult(text=text, tokens_used=tokens_used, cost_est=cost_est, cache_hit=False)


def call_claude(
    prompt: str,
    system: str = "",
    max_tokens: int | None = None,
    tag: str = "adhoc",
) -> ClaudeResult:
    """Backward-compatible alias — prefer call_llm for new code."""
    return call_llm(prompt, system=system, max_tokens=max_tokens, tag=tag)