"""Live readiness script must run without PYTHONPATH hacks."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_live_readiness_check_exits_zero():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "live_readiness_check.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={
            **__import__("os").environ,
            "APP_ENV": "development",
            "DASHBOARD_API_KEY": "test",
            "PYTHONPATH": str(ROOT),
        },
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "PIPELINE WIRED" in proc.stdout