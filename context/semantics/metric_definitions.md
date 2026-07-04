# Metric definitions

> Every definition line below is formula-shaped `<name> = <expr>` (lint check #4).
> These are the ONLY metric meanings; the LLM narrates them but never invents new ones.

complaint_count = count of complaint rows matching the filters
spike = weekly_anomalies row where z_score >= 3.0
z_score = (complaint_count - rolling_mean) / max(rolling_std, 1.0)
rolling_mean = mean of the trailing 8 weekly counts excluding the current week
lead_time = recall_date - alert_date
lead_days = (recall_date - alert_date) in days
median_lead_time = median of lead_days over backtest_results where caught = true
catch = backtest_results row where caught = true and alert_date < recall_date
catch_rate = count(caught = true) / count(all recalls in backtest_results)
top_model = the model with the highest complaint_count within the filter group
delta_absolute = period_b_count - period_a_count
delta_percent = 100.0 * (period_b_count - period_a_count) / nullif(period_a_count, 0)
