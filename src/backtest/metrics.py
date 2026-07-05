"""Backtest summary metrics (Phase 7)."""
from __future__ import annotations

import pandas as pd


def backtest_summary(results: pd.DataFrame) -> dict:
    caught = results[results["caught"] == True]  # noqa: E712
    total = len(results)
    caught_n = len(caught)
    median_lead = None
    if caught_n and "lead_days" in caught.columns:
        median_lead = float(caught["lead_days"].median())
    return {
        "recalls_total": total,
        "recalls_caught": caught_n,
        "catch_rate": round(caught_n / total, 4) if total else 0.0,
        "median_lead_days": median_lead,
    }