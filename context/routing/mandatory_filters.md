# Mandatory filters

Rules every retriever applies unconditionally, regardless of the user's phrasing. Encoded
in `src/qubot/retrievers.py`; documented here so the behavior is auditable.

- Always exclude rows where `date_received IS NULL` (complaints) or `recall_date IS NULL`
  (recalls). The source NHTSA feed carries a small number of unparseable dates.
- Complaint analysis is scoped to `date_received >= 2015-01-01` (the frozen analysis
  window; earlier rows are sparse and carry known date-quality issues).
- `weekly_anomalies` "spike" means `z_score >= 3.0` unless a playbook overrides `min_zscore`.
- `backtest_results.caught = true` requires `alert_date < recall_date` (strictly before) —
  post-recall complaint surges are publicity, not prediction, and never count as a catch.
- All connections are opened `read_only=True`; no retriever may write.
