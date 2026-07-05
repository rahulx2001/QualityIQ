"""LLM provider routing (Claude vs GLM via NVIDIA NIM)."""
from __future__ import annotations

import importlib
from types import SimpleNamespace

import pytest

import src.ai.claude_client as llm_mod


def _reload_config(monkeypatch, **env: str) -> None:
    for key in (
        "APP_ENV",
        "LLM_PROVIDER",
        "CLAUDE_API_KEY",
        "NVIDIA_API_KEY",
        "GLM_MODEL",
        "NVIDIA_BASE_URL",
        "DASHBOARD_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("QUBOT_TESTING", "1")
    monkeypatch.setenv("APP_ENV", env.get("APP_ENV", "development"))
    monkeypatch.setenv("DASHBOARD_API_KEY", env.get("DASHBOARD_API_KEY", "devkey"))

    import src.ai.claude_client as llm
    import src.config as cfg

    importlib.reload(cfg)
    importlib.reload(llm)


def test_glm_provider_requires_nvidia_key(monkeypatch):
    _reload_config(monkeypatch, LLM_PROVIDER="glm")
    with pytest.raises(llm_mod.LlmNotConfiguredError, match="NVIDIA_API_KEY"):
        llm_mod.call_claude("hello", system="sys", tag="test")


def test_claude_provider_requires_claude_key(monkeypatch):
    _reload_config(monkeypatch, LLM_PROVIDER="claude")
    with pytest.raises(llm_mod.LlmNotConfiguredError, match="CLAUDE_API_KEY"):
        llm_mod.call_claude("hello", system="sys", tag="test")


def test_glm_routes_to_openai_client(monkeypatch):
    _reload_config(
        monkeypatch,
        LLM_PROVIDER="glm",
        NVIDIA_API_KEY="nvapi-test-key",
        GLM_MODEL="z-ai/glm-5.2",
    )

    captured: dict = {}

    class _FakeMessage:
        content = '{"answer": "ok", "citations": []}'

    class _FakeChoice:
        message = _FakeMessage()

    class _FakeUsage:
        prompt_tokens = 10
        completion_tokens = 5

    class _FakeResponse:
        choices = [_FakeChoice()]
        usage = _FakeUsage()

    class _FakeCompletions:
        def create(self, **kwargs):
            captured.update(kwargs)
            return _FakeResponse()

    class _FakeClient:
        def __init__(self, **kwargs):
            captured["client_kwargs"] = kwargs

        chat = SimpleNamespace(completions=_FakeCompletions())

    monkeypatch.setattr(llm_mod, "OpenAI", _FakeClient)
    monkeypatch.setattr(llm_mod, "get_cached_response", lambda _k: None)
    monkeypatch.setattr(llm_mod, "cache_response", lambda *_a, **_k: None)
    monkeypatch.setattr(llm_mod, "log_claude_call", lambda **_k: None)
    monkeypatch.setattr(llm_mod, "check_budget", lambda: None)

    result = llm_mod.call_claude("question", system="system prompt", tag="qubot")

    assert result.text == '{"answer": "ok", "citations": []}'
    assert result.tokens_used == 15
    assert captured["model"] == "z-ai/glm-5.2"
    assert captured["client_kwargs"]["base_url"] == "https://integrate.api.nvidia.com/v1"
    assert captured["client_kwargs"]["api_key"] == "nvapi-test-key"
    assert captured["messages"] == [
        {"role": "system", "content": "system prompt"},
        {"role": "user", "content": "question"},
    ]


def test_settings_llm_configured_glm(monkeypatch):
    _reload_config(monkeypatch, LLM_PROVIDER="glm", NVIDIA_API_KEY="nvapi-real-key")
    import src.config as cfg

    assert cfg.settings.llm_configured is True


def test_invalid_llm_provider_rejected(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gpt4")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("DASHBOARD_API_KEY", "devkey")

    import src.config as cfg

    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        importlib.reload(cfg)