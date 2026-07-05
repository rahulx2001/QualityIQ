"""HTTP E2E for POST /api/ask (GAP 2 / FR1 surface integration)."""
from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("QUBOT_DB", "eval/qubot/fixtures/eval.duckdb")


@pytest.fixture(scope="module")
def client():
    from src.api.main import app

    return TestClient(app)


@pytest.fixture(autouse=True)
def offline_llm(monkeypatch):
    import src.qubot.synthesize as S
    from eval.qubot.offline_stub import offline_call_claude

    monkeypatch.setattr(S, "call_llm", offline_call_claude)


def test_ask_fast_path_no_llm(client):
    res = client.post(
        "/api/ask",
        json={"question": "how many steering complaints for the Civic this month"},
        headers={"X-API-Key": "devkey"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["plan"]["route_kind"] == "fast"
    assert body["plan"]["llm_calls"] == 0
    assert body["cost_usd"] == 0.0
    assert body.get("plan_id")
    for ev in body.get("evidence", []):
        assert "sql" not in ev


def test_ask_refusal_pii(client):
    res = client.post(
        "/api/ask",
        json={"question": "who filed ODI 11742988"},
        headers={"X-API-Key": "devkey"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["refused"] is True
    assert body["reason_code"] == "pii"
    assert body["suggestions"]


def test_ask_requires_api_key(client):
    import src.security as sec

    object.__setattr__(sec.settings, "dashboard_api_key", "test-secret-key")
    try:
        res = client.post("/api/ask", json={"question": "what is spiking"})
        assert res.status_code == 401
    finally:
        object.__setattr__(sec.settings, "dashboard_api_key", None)


def test_qubot_metrics_endpoint(client):
    client.post(
        "/api/ask",
        json={"question": "what is spiking this month"},
        headers={"X-API-Key": "devkey"},
    )
    res = client.get("/api/qubot/metrics", headers={"X-API-Key": "devkey"})
    assert res.status_code == 200
    assert "count" in res.json()