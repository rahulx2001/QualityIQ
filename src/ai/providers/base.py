"""LLM provider contract — inspired by AI-Usage AIProvider pattern."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderConfig:
    provider_id: str
    api_key: str
    model: str
    base_url: str | None = None


@dataclass(frozen=True)
class InvocationResult:
    text: str
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class ProviderMeta:
    id: str
    display_name: str
    default_model: str
    default_base_url: str | None
    key_env: str
    description: str


class LlmProvider(Protocol):
    meta: ProviderMeta

    def is_configured(self, config: ProviderConfig) -> bool: ...

    def invoke(
        self,
        prompt: str,
        *,
        system: str,
        max_tokens: int,
        config: ProviderConfig,
    ) -> InvocationResult: ...

    def test_connection(self, config: ProviderConfig) -> dict[str, str | bool]: ...