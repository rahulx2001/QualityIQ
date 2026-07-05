"""Auth fail-closed behavior."""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient


def test_config_import_safe_on_fresh_clone(monkeypatch):
    """Fresh env with no keys must not crash at import (audit P1)."""
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("CLAUDE_API_KEY", raising=False)
    monkeypatch.delenv("DASHBOARD_API_KEY", raising=False)

    import src.config as cfg

    importlib.reload(cfg)
    assert cfg.settings.is_development


def test_api_requires_key_when_not_development(monkeypatch):
    monkeypatch.setenv("QUBOT_TESTING", "1")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("ALLOWED_HOSTS", "127.0.0.1,localhost,testserver")
    monkeypatch.delenv("DASHBOARD_API_KEY", raising=False)

    import src.api.main as main_mod
    import src.config as cfg
    import src.security as sec

    importlib.reload(cfg)
    importlib.reload(sec)
    importlib.reload(main_mod)

    client = TestClient(main_mod.app)
    res = client.post("/api/ask", json={"question": "what is spiking"})
    assert res.status_code == 503