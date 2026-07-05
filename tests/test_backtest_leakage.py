"""Backtest temporal leakage tests (GAP 74 / blueprint §27)."""
from __future__ import annotations

from datetime import date

import duckdb
import pandas as pd
import pytest

from src.backtest.engine import replay_backtest, weekly_anomalies


@pytest.fixture(scope="module")
def warehouse_frames():
    con = duckdb.connect("eval/qubot/fixtures/eval.duckdb", read_only=True)
    complaints = con.execute("SELECT * FROM complaints").df()
    recalls = con.execute("SELECT * FROM recalls").df()
    con.close()
    return complaints, recalls


def test_weekly_anomalies_unchanged_before_cutoff(warehouse_frames):
    """Deleting post-cutoff complaints must not change any week the truncated run still reports."""
    complaints, _ = warehouse_frames
    cutoff = date(2024, 6, 15)

    full = weekly_anomalies(complaints)
    truncated = weekly_anomalies(complaints, cutoff_date=cutoff)
    # Compare only ISO weeks fully contained before cutoff (Mon-start weeks).
    week_end = pd.to_datetime(truncated["week"]) + pd.Timedelta(days=6)
    trunc_safe = truncated[week_end <= pd.Timestamp(cutoff)]
    full_pre = full[pd.to_datetime(full["week"]) + pd.Timedelta(days=6) <= pd.Timestamp(cutoff)]

    merged = trunc_safe.merge(
        full_pre,
        on=["make", "model", "component", "week"],
        suffixes=("_trunc", "_full"),
        how="left",
    )
    assert len(merged) == len(trunc_safe)
    assert merged["complaint_count_full"].notna().all()
    pd.testing.assert_series_equal(
        merged["complaint_count_trunc"].reset_index(drop=True),
        merged["complaint_count_full"].reset_index(drop=True),
        check_names=False,
    )
    pd.testing.assert_series_equal(
        merged["z_score_trunc"].reset_index(drop=True),
        merged["z_score_full"].reset_index(drop=True),
        check_names=False,
    )


def test_backtest_uses_only_pre_recall_anomalies(warehouse_frames):
    """Alert dates must be strictly before recall_date (no future leakage)."""
    complaints, recalls = warehouse_frames
    anomalies = weekly_anomalies(complaints)
    results = replay_backtest(recalls, anomalies)
    caught = results[results["caught"] == True]  # noqa: E712
    for _, row in caught.iterrows():
        assert row["alert_date"] is not None
        assert row["alert_date"] < row["recall_date"]
        assert row["lead_days"] is not None
        assert row["lead_days"] > 0