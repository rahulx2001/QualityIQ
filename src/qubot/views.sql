-- Plain views for the fast path (v3 §8.2).
-- DuckDB has NO materialized views, and at NHTSA scale full scans are already sub-second,
-- so these are convenience + readability only — there is no rebuild schedule to lie about.
-- The fast path's real property is that it SKIPS THE LLM, not that it is faster SQL.

CREATE OR REPLACE VIEW v_recent_90d_complaints AS
SELECT *
FROM complaints
WHERE date_received >= (SELECT max(date_received) FROM complaints) - INTERVAL 90 DAY;

CREATE OR REPLACE VIEW v_recent_90d_spikes AS
SELECT *
FROM weekly_anomalies
WHERE z_score >= 3.0
  AND week >= (SELECT max(date_received) FROM complaints) - INTERVAL 90 DAY;

CREATE OR REPLACE VIEW v_recent_30d_spikes AS
SELECT *
FROM weekly_anomalies
WHERE z_score >= 3.0
  AND week >= (SELECT max(date_received) FROM complaints) - INTERVAL 30 DAY;
