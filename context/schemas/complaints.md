# `complaints`

One row per NHTSA consumer complaint.

- **grain**: One row per NHTSA consumer complaint.
- **primary_key**: odi_number
- **date_column**: date_received

`component` is the primary (first-listed) NHTSA component; `components_raw` keeps the full comma-joined list. Citable id: `odi_number`.

## columns

| column | type |
|--------|------|
| odi_number | BIGINT |
| make | VARCHAR |
| model | VARCHAR |
| model_year | INTEGER |
| component | VARCHAR |
| components_raw | VARCHAR |
| summary | VARCHAR |
| crash | BOOLEAN |
| fire | BOOLEAN |
| injuries | INTEGER |
| deaths | INTEGER |
| manufacturer | VARCHAR |
| date_received | DATE |
