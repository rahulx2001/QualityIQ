# `backtest_results`

One row per recall campaign evaluated by the early-warning backtest.

- **grain**: One row per recall campaign evaluated by the early-warning backtest.
- **primary_key**: recall_id
- **date_column**: recall_date
- **row_count** (production warehouse): 289
- **row_count** (G0 eval fixture): 289
- **data_as_of** (max date_received): 2026-06-10

Phase-7 replay. `caught=true` means a qualifying anomaly (z>=3) fired STRICTLY before recall_date within 365d. `lead_days = recall_date - alert_date`.

## DESCRIBE (verbatim terminal output)

```
column_name	column_type	null	key	default	extra
recall_id	VARCHAR	YES	None	None	None
make	VARCHAR	YES	None	None	None
model	VARCHAR	YES	None	None	None
component	VARCHAR	YES	None	None	None
alert_date	DATE	YES	None	None	None
recall_date	DATE	YES	None	None	None
lead_days	DOUBLE	YES	None	None	None
caught	BOOLEAN	YES	None	None	None
```
