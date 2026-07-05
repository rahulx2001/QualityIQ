"""Global test defaults — hermetic env; .env must not leak into pytest."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_VENV_PYTHON = _PROJECT_ROOT / ".venv" / "bin" / "python"


def pytest_configure(config: pytest.Config) -> None:
    """Reject global pytest with wrong FastAPI (audit: use .venv/bin/python -m pytest)."""
    if not _VENV_PYTHON.exists():
        return
    if Path(sys.executable).resolve() != _VENV_PYTHON.resolve():
        raise pytest.UsageError(
            "Run tests with the project venv: .venv/bin/python -m pytest  (or: make test). "
            "Global pytest may install incompatible FastAPI and break /api/ask tests."
        )

# Must be set before any `import src.config` (blocks load_dotenv in config.py).
os.environ["QUBOT_TESTING"] = "1"
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("DASHBOARD_API_KEY", "devkey")
os.environ.setdefault("QUBOT_DB", "eval/qubot/fixtures/eval.duckdb")
os.environ.setdefault("QUBOT_SKIP_REPORT", "1")
os.environ.setdefault("ALLOWED_HOSTS", "127.0.0.1,localhost,testserver")


@pytest.fixture(autouse=True)
def _hermetic_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Re-apply hermetic defaults each test (survives importlib.reload in security tests)."""
    monkeypatch.setenv("QUBOT_TESTING", "1")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("DASHBOARD_API_KEY", "devkey")
    monkeypatch.setenv("QUBOT_DB", "eval/qubot/fixtures/eval.duckdb")
    monkeypatch.setenv("ALLOWED_HOSTS", "127.0.0.1,localhost,testserver")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDE_API_KEY", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)