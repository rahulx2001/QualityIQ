# `clusters`

One row per cluster_id.

- **grain**: One row per cluster_id.
- **primary_key**: cluster_id
- **date_column**: _(none — static cluster catalog)_
- **row_count** (production warehouse): 14
- **row_count** (G0 eval fixture): 14
- **data_as_of** (max date_received): 2026-06-10



## DESCRIBE (verbatim terminal output)

```
column_name	column_type	null	key	default	extra
cluster_id	BIGINT	YES	None	None	None
theme_label	VARCHAR	YES	None	None	None
size	BIGINT	YES	None	None	None
top_terms	VARCHAR	YES	None	None	None
```
