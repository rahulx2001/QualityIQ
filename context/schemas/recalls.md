# `recalls`

One row per NHTSA recall campaign.

- **grain**: One row per NHTSA recall campaign.
- **primary_key**: recall_id
- **date_column**: recall_date
- **row_count** (production warehouse): 289
- **row_count** (G0 eval fixture): 289
- **data_as_of** (max date_received): 2026-06-10

Citable id: `recall_id` (NHTSA campaign number, e.g. 23V456000).

## DESCRIBE (verbatim terminal output)

```
column_name	column_type	null	key	default	extra
recall_id	VARCHAR	YES	None	None	None
make	VARCHAR	YES	None	None	None
model	VARCHAR	YES	None	None	None
model_year	INTEGER	YES	None	None	None
component	VARCHAR	YES	None	None	None
component_full	VARCHAR	YES	None	None	None
summary	VARCHAR	YES	None	None	None
consequence	VARCHAR	YES	None	None	None
remedy	VARCHAR	YES	None	None	None
manufacturer	VARCHAR	YES	None	None	None
recall_date	DATE	YES	None	None	None
```
