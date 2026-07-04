# `recalls`

One row per NHTSA recall campaign.

- **grain**: One row per NHTSA recall campaign.
- **primary_key**: recall_id
- **date_column**: recall_date

`recall_id` is the NHTSA campaign number (e.g. 23V456000). `component` is the family before the first ':' in `component_full`. Citable id: `recall_id`.

## columns

| column | type |
|--------|------|
| recall_id | VARCHAR |
| make | VARCHAR |
| model | VARCHAR |
| model_year | INTEGER |
| component | VARCHAR |
| component_full | VARCHAR |
| summary | VARCHAR |
| consequence | VARCHAR |
| remedy | VARCHAR |
| manufacturer | VARCHAR |
| recall_date | DATE |
