"""HTTP tests for POST /api/ask/followup (server-side plan store)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    from src.api.main import app

    return TestClient(app)


@pytest.fixture(autouse=True)
def offline_llm(monkeypatch):
    import src.qubot.synthesize as S
    from eval.qubot.offline_stub import offline_call_claude

    monkeypatch.setattr(S, "call_llm", offline_call_claude)


def test_followup_requires_plan_id(client):
    res = client.post(
        "/api/ask/followup",
        json={"plan_id": "nonexistent-plan-id", "followup": "now filter to 2024"},
        headers={"X-API-Key": "devkey"},
    )
    assert res.status_code == 404


def test_followup_applies_safe_refinement(client):
    first = client.post(
        "/api/ask",
        json={"question": "how many steering complaints for the Civic this month"},
        headers={"X-API-Key": "devkey"},
    )
    assert first.status_code == 200
    body = first.json()
    plan_id = body["plan_id"]
    assert plan_id

    second = client.post(
        "/api/ask/followup",
        json={"plan_id": plan_id, "followup": "now filter to 2024"},
        headers={"X-API-Key": "devkey"},
    )
    assert second.status_code == 200
    fu = second.json()
    assert fu["plan"]["parent_plan_id"]
    assert any("year=2024" in c for c in fu["plan"]["followup_changes"])
    for ev in fu.get("evidence", []):
        assert "sql" not in ev


def test_ask_response_omits_sql(client):
    res = client.post(
        "/api/ask",
        json={"question": "what is spiking this month"},
        headers={"X-API-Key": "devkey"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body.get("plan_id")
    for ev in body.get("evidence", []):
        assert "sql" not in ev