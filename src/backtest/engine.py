"""Phase-7 time-travel replay — anomalies matched to real recalls (GAP 77).

Extracted from scripts/build_nhtsa_duckdb.py so leakage tests can import the same logic
the warehouse build uses. Everything at simulated date D uses only complaints with
date_received <= D (enforced via optional cutoff_date filter).
"""
from __future__ import annotations

from datetime import date

import pandas as pd

ROLLING_WEEKS = 8
MIN_HISTORY = 4
BACKTEST_LOOKBACK_DAYS = 365
BACKTEST_ZSCORE = 3.0


def weekly_anomalies(
    complaints: pd.DataFrame,
    *,
    cutoff_date: date | None = None,
) -> pd.DataFrame:
    """Per (make, model, component) weekly counts + trailing rolling z-score."""
    df = complaints.copy()
    if cutoff_date is not None:
        df["date_received"] = pd.to_datetime(df["date_received"])
        df = df[df["date_received"] <= pd.Timestamp(cutoff_date)]
    df["date_received"] = pd.to_datetime(df["date_received"])
    df["week"] = df["date_received"].dt.to_period("W-MON").dt.start_time.dt.date
    grp = (
        df.groupby(["make", "model", "component", "week"])
        .size()
        .reset_index(name="complaint_count")
        .sort_values(["make", "model", "component", "week"])
    )
    out_rows = []
    for (make, model, component), g in grp.groupby(["make", "model", "component"]):
        g = g.sort_values("week").reset_index(drop=True)
        counts = g["complaint_count"].astype(float)
        roll = counts.shift(1).rolling(ROLLING_WEEKS, min_periods=MIN_HISTORY)
        mean = roll.mean()
        std = roll.std(ddof=0)
        for i in range(len(g)):
            m, s = mean.iloc[i], std.iloc[i]
            if pd.isna(m) or pd.isna(s):
                continue
            s_eff = max(s, 1.0)
            z = float((counts.iloc[i] - m) / s_eff)
            out_rows.append(
                {
                    "make": make,
                    "model": model,
                    "component": component,
                    "week": g["week"].iloc[i],
                    "complaint_count": int(counts.iloc[i]),
                    "rolling_mean": round(float(m), 4),
                    "rolling_std": round(float(s), 4),
                    "z_score": round(z, 4),
                }
            )
    return pd.DataFrame(out_rows)


def replay_backtest(recalls: pd.DataFrame, anomalies: pd.DataFrame) -> pd.DataFrame:
    """For each recall, earliest qualifying anomaly STRICTLY before recall_date = a catch."""
    an = anomalies.copy()
    an["week"] = pd.to_datetime(an["week"])
    an = an[an["z_score"] >= BACKTEST_ZSCORE]
    rows = []
    for _, rec in recalls.iterrows():
        rdate = pd.to_datetime(rec["recall_date"])
        if pd.isna(rdate):
            continue
        window_start = rdate - pd.Timedelta(days=BACKTEST_LOOKBACK_DAYS)
        cand = an[
            (an["make"] == rec["make"])
            & (an["model"] == rec["model"])
            & (an["component"] == rec["component"])
            & (an["week"] < rdate)
            & (an["week"] >= window_start)
        ]
        if len(cand):
            alert = cand.sort_values("week").iloc[0]["week"]
            lead = int((rdate - alert).days)
            rows.append(
                {
                    "recall_id": rec["recall_id"],
                    "make": rec["make"],
                    "model": rec["model"],
                    "component": rec["component"],
                    "alert_date": alert.date(),
                    "recall_date": rdate.date(),
                    "lead_days": lead,
                    "caught": True,
                }
            )
        else:
            rows.append(
                {
                    "recall_id": rec["recall_id"],
                    "make": rec["make"],
                    "model": rec["model"],
                    "component": rec["component"],
                    "alert_date": None,
                    "recall_date": rdate.date(),
                    "lead_days": None,
                    "caught": False,
                }
            )
    return pd.DataFrame(rows)