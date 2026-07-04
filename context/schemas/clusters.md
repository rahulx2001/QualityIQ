# `clusters`

One row per complaint theme cluster.

- **grain**: One row per complaint theme cluster.
- **primary_key**: cluster_id
- **date_column**: none (dimension table)

Phase-5 output (TF-IDF + KMeans, K=14). `theme_label` is the top-3 TF-IDF terms.

## columns

| column | type |
|--------|------|
| cluster_id | BIGINT |
| theme_label | VARCHAR |
| size | BIGINT |
| top_terms | VARCHAR |
