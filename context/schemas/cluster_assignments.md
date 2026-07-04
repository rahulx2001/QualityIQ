# `cluster_assignments`

One row per complaint, mapping it to its theme cluster.

- **grain**: One row per complaint, mapping it to its theme cluster.
- **primary_key**: odi_number
- **date_column**: none (bridge table)

Phase-5 output. Join `odi_number` -> complaints, `cluster_id` -> clusters.

## columns

| column | type |
|--------|------|
| odi_number | BIGINT |
| cluster_id | INTEGER |
