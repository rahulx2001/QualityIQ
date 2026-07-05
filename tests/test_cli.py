"""CLI subcommand tests (Feature 5)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from src.qubot.cli import main

PROJECT = Path(__file__).resolve().parents[1]
PY = sys.executable
ENV = {"QUBOT_DB": str(PROJECT / "eval" / "qubot" / "fixtures" / "eval.duckdb")}


def test_cli_context_check():
    assert main(["context", "check"]) == 0


def test_cli_eval_status():
    assert main(["eval", "status"]) == 0


def test_cli_ask_subcommand(capsys):
    rc = main(["ask", "how many steering complaints for the Civic this month"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "route=" in out
    assert "data_as_of=" in out


def test_cli_backward_compat_raw_question(capsys):
    rc = main(["how many steering complaints for the Civic this month"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "route=fast" in out or "route=" in out


def test_module_main_backward_compat():
    proc = subprocess.run(
        [PY, "-m", "src.qubot", "how many steering complaints for the Civic this month"],
        cwd=PROJECT,
        env={**ENV, **__import__("os").environ},
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0
    assert "route=" in proc.stdout