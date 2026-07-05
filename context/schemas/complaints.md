# `complaints`

One row per NHTSA consumer complaint.

- **grain**: One row per NHTSA consumer complaint.
- **primary_key**: odi_number
- **date_column**: date_received
- **row_count** (production warehouse): 25305
- **row_count** (G0 eval fixture): 5320
- **data_as_of** (max date_received): 2026-06-10

`component` is the primary (first-listed) NHTSA component; `components_raw` keeps the full comma-joined list. Citable id: `odi_number`.

## DESCRIBE (verbatim terminal output)

```
column_name	column_type	null	key	default	extra
odi_number	BIGINT	YES	None	None	None
make	VARCHAR	YES	None	None	None
model	VARCHAR	YES	None	None	None
model_year	INTEGER	YES	None	None	None
component	VARCHAR	YES	None	None	None
components_raw	VARCHAR	YES	None	None	None
summary	VARCHAR	YES	None	None	None
crash	BOOLEAN	YES	None	None	None
fire	BOOLEAN	YES	None	None	None
injuries	INTEGER	YES	None	None	None
deaths	INTEGER	YES	None	None	None
manufacturer	VARCHAR	YES	None	None	None
date_received	DATE	YES	None	None	None
```
