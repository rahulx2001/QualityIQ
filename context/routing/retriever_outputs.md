# Retriever output column contracts (frozen for playbook `bind:` and synthesis)

Playbooks may only `bind:` fields listed here. Changing a retriever's output shape requires
updating this file and `context_lint.py` drift checks.

## sql_aggregate

| Column | Type | Notes |
|---|---|---|
| component | string | When grouped |
| model | string | When grouped |
| complaint_count | int | Aggregated count |

## spikes_in_window

| Column | Type | Notes |
|---|---|---|
| make | string | |
| model | string | |
| component | string | |
| week | date | Anomaly week |
| complaint_count | int | |
| z_score | float | |

## similar_complaints

| Column | Type | Notes |
|---|---|---|
| odi_number | string | |
| make | string | |
| model | string | |
| component | string | |
| date_received | date | |
| summary | string | Truncated |

## cluster_themes

| Column | Type | Notes |
|---|---|---|
| theme_label | string | Cluster label |
| complaint_count | int | |

## backtest_proof

| Column | Type | Notes |
|---|---|---|
| kind | string | `summary` or row detail |
| recall_id | string | NHTSA campaign id |
| make | string | |
| model | string | |
| component | string | |
| alert_date | date | Used by spike_before_recall bind |
| recall_date | date | Used by spike_before_recall bind |
| lead_days | int | |
| caught | bool | |
| median_lead_days | int | On `kind=summary` row only |
| caught_count | int | On summary row |
| min_lead_days | int | On summary row |
| max_lead_days | int | On summary row |

## comparison_delta

| Column | Type | Notes |
|---|---|---|
| period_a | int | Year |
| count_a | int | |
| period_b | int | Year |
| count_b | int | |
| delta_absolute | int | |
| delta_percent | float | Nullable when count_a=0 |