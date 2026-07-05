"""Retriever output-column contracts (v3 §21, context/routing/retriever_outputs.md)."""
from __future__ import annotations

import pytest

from src.qubot.retrievers import run_retriever
from src.qubot.schemas import Filters

FIXTURE_PARAMS = [
    ("sql_aggregate", {"filters": Filters(component="STEERING").model_dump(), "limit": 3},
     {"complaint_count"}),
    ("spikes_in_window", {"min_zscore": 2.0, "limit": 3},
     {"make", "model", "component", "week", "complaint_count", "z_score"}),
    ("similar_complaints", {"anchor_text": "steering vibration", "limit": 3},
     {"odi_number", "make", "model", "component", "date_received", "summary"}),
    ("cluster_themes", {
        "filters": Filters(component="STEERING").model_dump(),
        "limit": 3,
    }, {"cluster_id", "theme_label", "top_terms", "complaint_count"}),
    ("backtest_proof", {"only_caught": True},
     {"kind", "median_lead_days", "caught_count", "min_lead_days", "max_lead_days",
      "recall_id", "make", "model", "component", "alert_date", "recall_date",
      "lead_days", "caught"}),
    ("comparison_delta", {
        "filters": Filters().model_dump(),
        "year_a": 2022,
        "year_b": 2023,
    }, {"period_a", "count_a", "period_b", "count_b", "delta_absolute", "delta_percent"}),
]


@pytest.mark.parametrize("name,params,expected_cols", FIXTURE_PARAMS)
def test_retriever_output_columns(name, params, expected_cols):
    ev, _, _ = run_retriever(name, params)
    assert ev.rows, f"{name} returned no rows"
    seen = set()
    for row in ev.rows:
        seen.update(row.keys())
    missing = expected_cols - seen
    assert not missing, f"{name} missing columns: {sorted(missing)}"