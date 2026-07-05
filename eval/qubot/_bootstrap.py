"""Shared env bootstrap for eval entrypoints (fresh clone / production-default APP_ENV)."""
from __future__ import annotations

import os


def bootstrap_eval_env() -> None:
    """Offline eval/report must not require production secrets at import time."""
    os.environ.setdefault("APP_ENV", "development")
    os.environ.setdefault("DASHBOARD_API_KEY", "offline-eval")