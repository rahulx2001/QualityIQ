"""Verify live eval publish prerequisites (v3 §10.6)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

root = Path(__file__).resolve().parents[1]
if str(root) not in sys.path:
    sys.path.insert(0, str(root))
load_dotenv(root / ".env")

os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("DASHBOARD_API_KEY", "offline-eval")

from src.config import settings

if not settings.llm_configured:
    provider = settings.llm_provider
    key_name = "NVIDIA_API_KEY" if provider == "glm" else "CLAUDE_API_KEY"
    print(
        f"LIVE EVAL BLOCKED: set LLM_PROVIDER={provider} and {key_name} in .env "
        "(copy from .env.example).\n"
        "Then run: make eval-live-publish",
        file=sys.stderr,
    )
    raise SystemExit(1)

from src.ai.claude_client import PRICING_PLACEHOLDER

if PRICING_PLACEHOLDER:
    print(
        "LIVE EVAL BLOCKED: PRICING_PLACEHOLDER is True — configure real token rates first.",
        file=sys.stderr,
    )
    raise SystemExit(1)

baseline_live = root / "eval" / "qubot" / "baseline_live.json"
if not baseline_live.exists():
    print("NOTE: baseline_live.json will be created by --write-baseline after live eval.")
print(
    f"LLM ready — provider={settings.llm_provider} "
    f"model={settings.glm_model if settings.llm_provider == 'glm' else settings.claude_model}"
)