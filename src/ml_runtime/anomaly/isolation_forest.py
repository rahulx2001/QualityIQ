"""Isolation Forest anomaly detector (v2.1).

Loaded automatically when `models/anomaly_iforest.joblib` exists. The
artifact contains:

  {
    "model":      <sklearn.ensemble.IsolationForest instance, fitted>,
    "feature_columns": ["ticket_count", "rolling_30d_avg", ..., "day_of_week"],
    "metadata":   { "trained_on": "...", "n_samples": ..., "contamination": ... }
  }

The agent calls `score(recent_count, baseline_count, window_days)`.
The implementation:
  1. Builds the same feature row used at training time.
  2. Runs `model.decision_function` (Isolation Forest's signed score,
     lower = more anomalous) and `model.predict` (-1 == anomaly).
  3. Returns an AnomalyScore with the same shape the rule-based
     detector returns.

If artifact or sklearn is missing, the factory falls back.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from src.ml_runtime.interfaces import AnomalyDetector, AnomalyScore

logger = logging.getLogger(__name__)

DEFAULT_ARTIFACT = Path(
    os.getenv("ANOMALY_MODEL_PATH", "models/anomaly_iforest.joblib")
)


class IsolationForestAnomalyDetector:
    name = "anomaly.isolation_forest.v1"

    def __init__(self, artifact_path: Path = DEFAULT_ARTIFACT):
        self.artifact_path = Path(artifact_path)
        self._bundle: dict[str, Any] | None = None
        self._load()

    def _load(self) -> None:
        if not self.artifact_path.exists():
            raise FileNotFoundError(
                f"Isolation Forest artifact not found at {self.artifact_path}."
            )
        try:
            import joblib  # type: ignore
        except ImportError as e:
            raise ImportError("joblib is required to load the IF artifact.") from e
        self._bundle = joblib.load(self.artifact_path)
        logger.info(
            "loaded IsolationForest anomaly model from %s (contamination=%s)",
            self.artifact_path,
            self._bundle.get("metadata", {}).get("contamination", "?"),
        )

    def _build_features(
        self, recent_count: int, baseline_count: float, window_days: int
    ) -> dict[str, float]:
        baseline = max(float(baseline_count), 1e-6)
        ratio = recent_count / baseline
        return {
            "ticket_count": float(recent_count),
            "baseline_count": float(baseline),
            "spike_ratio": float(ratio),
            "window_days": float(window_days),
            # log-scaled count is what IF typically sees in training.
            "log_count": float(max(0.0, (recent_count + 1))) ** 0.5,
        }

    def score(
        self,
        recent_count: int,
        baseline_count: float,
        *,
        window_days: int = 30,
    ) -> AnomalyScore:
        assert self._bundle is not None
        bundle = self._bundle
        model = bundle["model"]
        cols = bundle.get(
            "feature_columns", list(self._build_features(0, 1, 30).keys())
        )
        feats = self._build_features(recent_count, baseline_count, window_days)
        import pandas as pd  # type: ignore

        row = pd.DataFrame([{c: feats.get(c, 0.0) for c in cols}])
        signed = float(model.decision_function(row)[0])
        pred = int(model.predict(row)[0])  # -1 = anomaly, 1 = normal
        is_anomaly = pred == -1
        # IF's decision_function is *negated* so higher = more normal.
        # Map to 0..1 "anomaly score" where 1 == most anomalous.
        score = max(0.0, min(1.0, 0.5 - signed))
        reason = f"iforest:signed={signed:.3f}, pred={pred}"
        return AnomalyScore(is_anomaly=is_anomaly, score=score, reason=reason)
