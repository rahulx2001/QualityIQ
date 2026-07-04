"""Server-side Claude client with cache, budget cap, and sanitized logging."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from anthropic import Anthropic

from src.config import settings
from src.data.db import cache_response, get_cached_response, get_today_claude_cost, log_claude_call
from src.security import cache_key_for_prompt, sanitize_log

logger = logging.getLogger(__name__)


class BudgetExceededError(RuntimeError):
    pass


@dataclass(frozen=True)
class ClaudeResult:
    text: str
    tokens_used: int
    cost_est: float
    cache_hit: bool


def estimate_cost(tokens_used: int) -> float:
    # Conservative placeholder for student project monitoring.
    return round(tokens_used * 0.000003, 6)


def check_budget() -> None:
    today_cost = get_today_claude_cost()
    if today_cost >= settings.max_daily_claude_cost:
        raise BudgetExceededError(f"Daily Claude budget of ${settings.max_daily_claude_cost:.2f} exceeded")


def call_claude(
    prompt: str,
    system: str = "",
    max_tokens: int | None = None,
    tag: str = "adhoc",
) -> ClaudeResult:
    """The ONE LLM client (v3 §1.1). Prompt-first, back-compatible with existing callers.

    ``tag`` attributes cost in the ledger ("qubot", "qubot_repair", "rca", ...). It replaces
    phase-8's per-call report_id and flows into the existing log_claude_call row.
    """
    if not settings.claude_api_key:
        raise RuntimeError("CLAUDE_API_KEY is not configured")

    # Tag participates in the cache key so a repair prompt never collides with a synthesis
    # prompt that happens to hash the same.
    key = cache_key_for_prompt(prompt, f"{system}\n#tag={tag}")
    cached = get_cached_response(key)
    if cached:
        return ClaudeResult(text=cached, tokens_used=0, cost_est=0.0, cache_hit=True)

    check_budget()
    started = time.time()
    client = Anthropic(api_key=settings.claude_api_key)
    response = client.messages.create(
        model=settings.claude_model,
        max_tokens=max_tokens or settings.max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text if response.content else ""
    input_tokens = getattr(response.usage, "input_tokens", 0) or 0
    output_tokens = getattr(response.usage, "output_tokens", 0) or 0
    tokens_used = input_tokens + output_tokens
    cost_est = estimate_cost(tokens_used)
    duration = time.time() - started

    cache_response(key, text, tokens_used)
    log_claude_call(
        prompt_hash=key,
        tokens_used=tokens_used,
        cost_est=cost_est,
        latency_ms=int(duration * 1000),
    )
    logger.info(sanitize_log(f"Claude call tag={tag} prompt={key} tokens={tokens_used} cost={cost_est}"))
    return ClaudeResult(text=text, tokens_used=tokens_used, cost_est=cost_est, cache_hit=False)
