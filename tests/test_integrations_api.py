from __future__ import annotations

import importlib

from fastapi.testclient import TestClient


def _client(monkeypatch, tmp_path):
    db_path = tmp_path / "ops.duckdb"
    monkeypatch.setenv("OPS_DB_PATH", str(db_path))
    monkeypatch.setenv("QUBOT_TESTING", "1")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("DASHBOARD_API_KEY", "devkey")
    monkeypatch.setenv("LLM_PROVIDER", "claude")

    import src.config as cfg
    import src.ai.llm_config_store as store
    import src.data.db as db
    import src.api.main as main

    importlib.reload(cfg)
    importlib.reload(db)
    importlib.reload(store)
    importlib.reload(main)
    return TestClient(main.app)


def test_list_llm_providers(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    res = client.get("/api/v1/integrations/llm-providers", headers={"X-API-Key": "devkey"})
    assert res.status_code == 200
    body = res.json()
    assert "providers" in body
    assert len(body["providers"]) >= 3
    ids = {p["id"] for p in body["providers"]}
    assert {"claude", "glm", "openrouter"} <= ids