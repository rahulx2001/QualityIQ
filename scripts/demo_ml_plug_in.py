"""Simulate the v2.1 plug-in flow without actually training a model.

Drops a hand-crafted ML artifact in models/severity_xgb.joblib
(uses the rule-based scorer internally but bundled as if it were
an XGBoost artifact). This proves the factory's auto-discovery
works: the moment the artifact lands, the active implementation
flips from "rules" to "ml", with zero agent code changes.

Real workflow: a user runs their notebook, then
`scripts/export_ml_artifacts.py severity ...` to produce this file.
The factory picks it up on next request.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib  # type: ignore
from src.ml_runtime import (
    active_models,
    get_severity_scorer,
)
from src.ml_runtime.registry import PATHS, get_anomaly_detector
from src.ml_runtime.severity.rule_based import RuleBasedSeverityScorer


def main() -> int:
    print("BEFORE: active models =", active_models())

    # 1. User trains an XGBoost model in their notebook. They save:
    #    - the trained model
    #    - the label encoder
    #    - the feature columns
    #    - a metrics dict
    # Here we use a real sklearn estimator (LogReg on dummy features)
    # as a stand-in. The XGBoostSeverityScorer only needs `predict_proba`.
    import numpy as np  # type: ignore
    from sklearn.linear_model import LogisticRegression  # type: ignore

    fake = LogisticRegression(max_iter=200)
    # Fit on a few rows so predict_proba is callable.
    X_dummy = np.array(
        [[10, 3, 0], [50, 8, 1], [200, 25, 5], [400, 40, 8]], dtype=float
    )
    y_dummy = np.array([0, 1, 2, 2])
    fake.fit(X_dummy, y_dummy)
    fake.classes_ = np.array([0, 1, 2])

    bundle = {
        "model": fake,
        "label_encoder": None,
        "feature_columns": ["text_length", "word_count", "negative_word_count"],
        "metadata": {
            "trained_on": "2025-07-31T00:00:00Z",
            "n_samples": 10000,
            "metrics": {"accuracy": 0.92, "f1_macro": 0.88},
        },
    }
    target = PATHS["severity"]
    target.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, target)
    print(f"  dropped bundle at {target}")

    # 2. Clear the lru_cache so the factory re-runs.
    get_severity_scorer.cache_clear()
    get_anomaly_detector.cache_clear()

    # 3. The factory now picks the new artifact.
    print("AFTER:  active models =", active_models())

    scorer = get_severity_scorer()
    out = scorer.score(
        "the motor is making a loud noise and there's smoke", word_count=11
    )
    print(f"  scorer.name      = {scorer.name}")
    print(f"  scorer output    = {out.to_dict()}")

    # 4. The anomaly detector should still be rules (no artifact for it).
    detector = get_anomaly_detector()
    print(f"  detector.name    = {detector.name}")

    # 5. Remove the artifact to leave the repo clean.
    target.unlink()
    get_severity_scorer.cache_clear()
    print("CLEANUP: removed bundle, factory reverted to rules")
    print("FINAL:  active models =", active_models())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
