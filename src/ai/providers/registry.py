"""Provider registry — single entry for Qubot LLM routing."""
from __future__ import annotations

from src.ai.providers.base import LlmProvider, ProviderConfig, ProviderMeta
from src.ai.providers.claude import ClaudeProvider
from src.ai.providers.glm import GlmProvider
from src.ai.providers.openrouter import OpenRouterProvider

_PROVIDERS: dict[str, LlmProvider] = {
    "claude": ClaudeProvider(),
    "glm": GlmProvider(),
    "openrouter": OpenRouterProvider(),
}


def list_provider_meta() -> list[ProviderMeta]:
    return [p.meta for p in _PROVIDERS.values()]


def get_provider(provider_id: str) -> LlmProvider:
    pid = provider_id.strip().lower()
    if pid not in _PROVIDERS:
        raise KeyError(f"Unknown LLM provider: {provider_id}")
    return _PROVIDERS[pid]


def provider_rates(provider_id: str) -> tuple[float, float]:
    """USD per input/output token (rough list rates for budget ledger)."""
    if provider_id == "glm":
        return 1.0 / 1_000_000, 3.0 / 1_000_000
    if provider_id == "openrouter":
        return 3.0 / 1_000_000, 15.0 / 1_000_000
    return 3.0 / 1_000_000, 15.0 / 1_000_000