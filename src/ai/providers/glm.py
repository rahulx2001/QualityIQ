from __future__ import annotations

from openai import OpenAI

from src.ai.providers.base import InvocationResult, ProviderConfig, ProviderMeta


class GlmProvider:
    meta = ProviderMeta(
        id="glm",
        display_name="NVIDIA NIM (GLM)",
        default_model="z-ai/glm-5.2",
        default_base_url="https://integrate.api.nvidia.com/v1",
        key_env="NVIDIA_API_KEY",
        description="GLM via NVIDIA NIM OpenAI-compatible endpoint.",
    )

    def is_configured(self, config: ProviderConfig) -> bool:
        key = (config.api_key or "").strip()
        return bool(key) and not key.startswith("nvapi-your-key")

    def invoke(
        self,
        prompt: str,
        *,
        system: str,
        max_tokens: int,
        config: ProviderConfig,
    ) -> InvocationResult:
        base_url = config.base_url or self.meta.default_base_url
        client = OpenAI(base_url=base_url, api_key=config.api_key)
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        response = client.chat.completions.create(
            model=config.model or self.meta.default_model,
            messages=messages,
            temperature=0,
            max_tokens=max_tokens,
        )
        choice = response.choices[0] if response.choices else None
        text = (choice.message.content or "") if choice and choice.message else ""
        usage = response.usage
        input_tokens = getattr(usage, "prompt_tokens", 0) or 0 if usage else 0
        output_tokens = getattr(usage, "completion_tokens", 0) or 0 if usage else 0
        return InvocationResult(text=text, input_tokens=input_tokens, output_tokens=output_tokens)

    def test_connection(self, config: ProviderConfig) -> dict[str, str | bool]:
        result = self.invoke(
            "Reply with exactly: ok",
            system="Connectivity test.",
            max_tokens=16,
            config=config,
        )
        return {
            "ok": bool(result.text.strip()),
            "message": "NVIDIA NIM reachable",
            "model": config.model or self.meta.default_model,
        }