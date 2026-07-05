"""Rule-based anomaly detector (v2 default).

`// ML-DEFERRABLE`: replaced by `isolation_forest.py` once
`models/anomaly_iforest.joblib` exists. The output shape is identical.
"""

from __future__ import annotations

from src.ml_runtime.interfaces import AnomalyDetector, AnomalyScore


class RuleBasedAnomalyDetector:
    name = "anomaly.rules.v1"

    # Defaults match the architecture's G.1 spirit.
    MIN_SPIKE_RATIO = 2.0

    def score(
        self,
        recent_count: int,
        baseline_count: float,
        *,
        window_days: int = 30,
    ) -> AnomalyScore:
        baseline = max(float(baseline_count), 1e-6)
        ratio = recent_count / baseline
        is_anomaly = ratio >= self.MIN_SPIKE_RATIO and recent_count >= 5
        # Map ratio to a 0..1 "anomaly score" where 1 == most anomalous.
        score = min(1.0, max(0.0, (ratio - 1.0) / 4.0))
        reason = f"rule:count>={self.MIN_SPIKE_RATIO}x baseline (ratio={ratio:.2f}, recent={recent_count}, baseline={baseline:.1f})"
        return AnomalyScore(is_anomaly=is_anomaly, score=score, reason=reason)
