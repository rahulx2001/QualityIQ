"""Runtime Qubot paths — read env at call time (not import time)."""
from __future__ import annotations

import os


def qubot_db_path() -> str:
    return os.getenv("QUBOT_DB", "data/nhtsa.duckdb")