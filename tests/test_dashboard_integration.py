"""Dashboard ↔ API local integration checks (final verification audit P1/P2)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "dashboard"


def test_local_port_alignment_documented():
    """Vite :8787 proxies /api to backend :8000; CORS allows dashboard origin."""
    vite = (DASHBOARD / "vite.config.js").read_text(encoding="utf-8")
    api_js = (DASHBOARD / "src" / "lib" / "api.js").read_text(encoding="utf-8")
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "port: 8787" in vite
    assert '"/api": "http://127.0.0.1:8000"' in vite
    assert 'VITE_API_BASE || ""' in api_js
    assert "8787" in env_example
    assert "--port 8000" in readme
    assert "8787" in readme


def test_recall_citation_regex_matches_v3_format():
    """Valid campaign numbers like 21V123000 must classify as recall, not ODI."""
    text = (DASHBOARD / "src" / "lib" / "skewaiResponses.js").read_text(encoding="utf-8")
    assert r"\d{2}[VESTC]\d{6}" in text
    assert "21V-123" not in text


@pytest.fixture(scope="module")
def client():
    from src.api.main import app

    return TestClient(app)


@pytest.fixture(autouse=True)
def offline_llm(monkeypatch):
    import src.qubot.synthesize as S
    from eval.qubot.offline_stub import offline_call_claude

    monkeypatch.setattr(S, "call_llm", offline_call_claude)


def test_dashboard_omnibox_api_path(client):
    """RootCauseAIPanel path: POST /api/ask with API key returns QubotAnswer shape."""
    res = client.post(
        "/api/ask",
        json={"question": "how many steering complaints for the Civic this month"},
        headers={"X-API-Key": "devkey"},
    )
    assert res.status_code == 200
    body = res.json()
    for key in ("answer", "plan", "refused", "data_as_of", "cost_usd"):
        assert key in body
    assert body["plan"]["route_kind"] == "fast"


def test_cors_allows_dashboard_dev_origin(client):
    """Browser omnibox from :8787 must pass CORS preflight to :8000."""
    res = client.options(
        "/api/ask",
        headers={
            "Origin": "http://127.0.0.1:8787",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-api-key,content-type",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://127.0.0.1:8787"


def test_recall_href_builder_logic():
    """Mirror of skewaiResponses citationHref for 21V123000."""
    recall_re = re.compile(r"^\d{2}[VESTC]\d{6}$", re.I)
    cid = "21V123000"
    assert recall_re.match(cid)
    href = f"https://www.nhtsa.gov/recalls?nhtsaId={cid}"
    assert "recalls" in href and "21V123000" in href