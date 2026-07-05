"""Point Qubot tests at the committed fixture DB and install the offline narrator stub."""
import os

os.environ.setdefault("QUBOT_DB", "eval/qubot/fixtures/eval.duckdb")

import pytest


@pytest.fixture(autouse=True)
def _offline_llm(monkeypatch):
    import src.qubot.synthesize as S
    from eval.qubot.offline_stub import offline_call_claude
    monkeypatch.setattr(S, "call_llm", offline_call_claude)
    yield
