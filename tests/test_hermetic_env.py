"""Prove the suite stays green when a real .env is present on disk."""
from __future__ import annotations

import importlib
from pathlib import Path

import pytest


def test_qubot_testing_blocks_dotenv_reload(monkeypatch):
    """importlib.reload(cfg) must not re-inject .env secrets (audit P1)."""
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        pytest.skip("no .env on disk")

    monkeypatch.setenv("QUBOT_TESTING", "1")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDE_API_KEY", raising=False)

    import src.config as cfg

    importlib.reload(cfg)
    assert cfg.settings.llm_provider == "claude"
    assert not cfg.settings.llm_configured