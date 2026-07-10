from __future__ import annotations

from anthropic import Anthropic

from src.ai.providers.base import InvocationResult, ProviderConfig, ProviderMeta


class ClaudeProvider:
    meta = ProviderMeta(
        id="claude",
        display_name="Anthropic Claude",
        default_model="claude-sonnet-4-6",
        default_base_url=None,
        key_env="CLAUDE_API_KEY",
        description="Anthropic Messages API for Qubot narration and RCA.",
    )

    def is_configured(self, config: ProviderConfig) -> bool:
        key = (config.api_key or "").strip()
        return bool(key) and not key.startswith("sk-ant-your-key")

    def invoke(
        self,
        prompt: str,
        *,
        system: str,
        max_tokens: int,
        config: ProviderConfig,
    ) -> InvocationResult:
        client = Anthropic(api_key=config.api_key)
        response = client.messages.create(
            model=config.model or self.meta.default_model,
            max_tokens=max_tokens,
            temperature=0,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text if response.content else ""
        input_tokens = getattr(response.usage, "input_tokens", 0) or 0
        output_tokens = getattr(response.usage, "output_tokens", 0) or 0
        return InvocationResult(text=text, input_tokens=input_tokens, output_tokens=output_tokens)

    def test_connection(self, config: ProviderConfig) -> dict[str, str | bool]:
        result = self.invoke(
            "Reply with exactly: ok",
            system="You are a connectivity test.",
            max_tokens=16,
            config=config,
        )
        return {
            "ok": bool(result.text.strip()),
            "message": "Claude API reachable",
            "model": config.model or self.meta.default_model,
        }