# `weekly_anomalies`

One row per (make, model, component, week) — a weekly complaint-volume observation with its trailing rolling z-score.

- **grain**: One row per (make, model, component, week) — a weekly complaint-volume observation with its trailing rolling z-score.
- **primary_key**: (make, model, component, week)
- **date_column**: week

Phase-3 output. `z_score` uses a trailing 8-week window excluding the current week, std floored at 1.0. A spike is z_score >= 3.0.

## columns

| column | type |
|--------|------|
| make | VARCHAR |
| model | VARCHAR |
| component | VARCHAR |
| week | DATE |
| complaint_count | BIGINT |
| rolling_mean | DOUBLE |
| rolling_std | DOUBLE |
| z_score | DOUBLE |
