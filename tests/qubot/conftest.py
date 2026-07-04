"""Point Qubot tests at the committed fixture DB and install the offline narrator stub
BEFORE any qubot module is imported (modules read QUBOT_DB at import time)."""
import os

os.environ.setdefault("QUBOT_DB", "eval/qubot/fixtures/eval.duckdb")

import pytest


@pytest.fixture(autouse=True)
def _offline_llm(monkeypatch):
    import src.qubot.synthesize as S
    from eval.qubot.offline_stub import offline_call_claude
    monkeypatch.setattr(S, "call_claude", offline_call_claude)
    yield
