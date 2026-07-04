# `backtest_results`

One row per recall campaign evaluated by the early-warning backtest.

- **grain**: One row per recall campaign evaluated by the early-warning backtest.
- **primary_key**: recall_id
- **date_column**: recall_date

Phase-7 replay. `caught=true` means a qualifying anomaly (z>=3) fired STRICTLY before recall_date within 365d. `lead_days = recall_date - alert_date`. `alert_date`/`lead_days` are NULL when not caught.

## columns

| column | type |
|--------|------|
| recall_id | VARCHAR |
| make | VARCHAR |
| model | VARCHAR |
| component | VARCHAR |
| alert_date | DATE |
| recall_date | DATE |
| lead_days | DOUBLE |
| caught | BOOLEAN |
