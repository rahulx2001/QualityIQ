# Join keys

How the six tables relate. Used by the `spike_before_recall` playbook and by anyone
reading the audit trail.

- `complaints.odi_number` = `cluster_assignments.odi_number`  (a complaint's theme)
- `cluster_assignments.cluster_id` = `clusters.cluster_id`     (theme label + top terms)
- `weekly_anomalies.(make, model, component)` aligns with `complaints.(make, model, component)`
- `backtest_results.recall_id` = `recalls.recall_id`
- `backtest_results.(make, model, component)` aligns with `weekly_anomalies.(make, model, component)`
  — this is the join the backtest itself used to match anomalies to recalls.

Time alignment: a recall's early-warning window is `[alert_date - 90d, recall_date]`, which
`weekly_anomalies.week` is filtered against in the `spike_before_recall` playbook.
