# `weekly_anomalies`

One row per (make, model, component, week).

- **grain**: One row per (make, model, component, week).
- **primary_key**: (make, model, component, week)
- **date_column**: week
- **row_count** (production warehouse): 13094
- **row_count** (G0 eval fixture): 2604
- **data_as_of** (max date_received): 2026-06-10

Phase-3 rolling z-score spikes. `z_score >= 3` marks a spike.

## DESCRIBE (verbatim terminal output)

```
column_name	column_type	null	key	default	extra
make	VARCHAR	YES	None	None	None
model	VARCHAR	YES	None	None	None
component	VARCHAR	YES	None	None	None
week	DATE	YES	None	None	None
complaint_count	BIGINT	YES	None	None	None
rolling_mean	DOUBLE	YES	None	None	None
rolling_std	DOUBLE	YES	None	None	None
z_score	DOUBLE	YES	None	None	None
```
