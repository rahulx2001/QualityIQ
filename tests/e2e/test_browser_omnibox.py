"""Browser E2E: dashboard omnibox reaches POST /api/ask and renders answer card (audit P2).

Requires: pip install -r requirements-e2e.txt && playwright install chromium
Skips gracefully when playwright is not installed.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

pytest.importorskip("playwright")
from playwright.sync_api import sync_playwright  # noqa: E402


def _wait_url(url: str, timeout: float = 30.0) -> None:
    import urllib.request

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url, timeout=1)
            return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"server not ready: {url}")


@pytest.fixture(scope="module")
def api_server():
    """Start FastAPI on :8000 for the browser test."""
    env = {**dict(os.environ), "QUBOT_DB": "eval/qubot/fixtures/eval.duckdb"}
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.api.main:app", "--port", "8000"],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_url("http://127.0.0.1:8000/health")
        yield "http://127.0.0.1:8000"
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@pytest.fixture(scope="module")
def vite_server(api_server):
    """Start Vite dev server on :8787 with /api proxy to API."""
    dashboard = ROOT / "dashboard"
    if not (dashboard / "node_modules").is_dir():
        pytest.skip("dashboard node_modules missing — run npm install in dashboard/")
    env = {**dict(os.environ)}
    proc = subprocess.Popen(
        ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "8787"],
        cwd=str(dashboard),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_url("http://127.0.0.1:8787/dashboard/", timeout=45.0)
        yield "http://127.0.0.1:8787"
    finally:
        proc.terminate()
        proc.wait(timeout=15)


def test_browser_fetch_ask_matches_documented_ports(api_server):
    """API contract on :8000 — use Playwright request context (avoids browser CORS)."""
    with sync_playwright() as p:
        ctx = p.request.new_context(
            extra_http_headers={
                "Content-Type": "application/json",
                "X-API-Key": "devkey",
            }
        )
        resp = ctx.post(
            f"{api_server}/api/ask",
            data={"question": "how many steering complaints for the Civic this month"},
        )
        body = resp.json()
        ctx.dispose()

    assert resp.status == 200
    assert body["plan"]["route_kind"] == "fast"
    assert body["plan"]["llm_calls"] == 0
    assert "answer" in body


def test_dashboard_omnibox_renders_answer_card(vite_server):
    """Full UI path: open dashboard, submit omnibox query, assert answer card."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{vite_server}/dashboard/brief", wait_until="networkidle")
        page.click("#rcaiCollapsedLauncher .rcai-launcher-brand")
        page.wait_for_selector(".rcai-textarea", timeout=10_000)
        question = "how many steering complaints for the Civic this month"
        page.fill(".rcai-textarea", question)
        page.keyboard.press("Enter")
        # Skeleton uses the same card class — wait for a real narrative, not the loader.
        narrative = page.locator(
            ".rcai-answer-card:not(.rcai-answer-card--skeleton) .rcai-narrative"
        ).last
        narrative.wait_for(state="visible", timeout=20_000)
        card_text = narrative.inner_text()
        browser.close()

    assert "steering" in card_text.lower() or "complaint" in card_text.lower()
    assert "civic" in card_text.lower() or "complaint" in card_text.lower()