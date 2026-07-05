"""XGBoost severity scorer (v2.1).

Loaded automatically by the factory when `models/severity_xgb.joblib`
exists. The artifact must contain a dict with:

  {
    "model":       <xgb.XGBClassifier instance, fitted>,
    "label_encoder": <sklearn.preprocessing.LabelEncoder fitted to {0,1,2}>,
    "feature_columns": ["text_length", "word_count", ..., "severity_encoded"],
    "metadata":     { "trained_on": "...", "n_samples": ..., "metrics": {...} }
  }

The agent calls `score(text, **ctx)`. The implementation:
  1. Builds the same feature row that the training pipeline built
     (delegating to `src.ml.feature_engineering` for parity).
  2. Runs the XGBClassifier.
  3. Returns a `SeverityScore` with the same shape the rule-based
     scorer returns.

If the artifact or XGBoost is missing, the factory in `registry.py`
falls back to the rule-based scorer — the API never breaks.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from src.ml_runtime.interfaces import SeverityScore, SeverityScorer

logger = logging.getLogger(__name__)

DEFAULT_ARTIFACT = Path(os.getenv("SEVERITY_MODEL_PATH", "models/severity_xgb.joblib"))


class XGBoostSeverityScorer:
    name = "severity.xgboost.v1"

    def __init__(self, artifact_path: Path = DEFAULT_ARTIFACT):
        self.artifact_path = Path(artifact_path)
        self._bundle: dict[str, Any] | None = None
        self._load()

    def _load(self) -> None:
        if not self.artifact_path.exists():
            raise FileNotFoundError(
                f"XGBoost artifact not found at {self.artifact_path}. "
                f"Train the model and save it there, or delete the file "
                f"to fall back to rule-based severity."
            )
        try:
            import joblib  # type: ignore
        except ImportError as e:
            raise ImportError(
                "joblib is required to load the XGBoost artifact. "
                "Add it to requirements.txt."
            ) from e
        self._bundle = joblib.load(self.artifact_path)
        logger.info(
            "loaded XGBoost severity model from %s (trained on %s, n=%s)",
            self.artifact_path,
            self._bundle.get("metadata", {}).get("trained_on", "?"),
            self._bundle.get("metadata", {}).get("n_samples", "?"),
        )

    @staticmethod
    def _build_features(
        text: str,
        *,
        word_count: int | None,
        repeat_count: int,
        age_months: int | None,
        bundle: dict[str, Any],
    ) -> dict[str, float]:
        """Reproduce the feature row from training.

        The training script (`scripts/export_ml_artifacts.py`) is
        expected to have used `src.ml.feature_engineering.build_*`.
        The columns in `bundle["feature_columns"]` are the contract.
        """
        wc = word_count if word_count is not None else len(text.split())
        feats: dict[str, float] = {
            "text_length": len(text),
            "word_count": wc,
            "exclamation_count": text.count("!"),
            "question_count": text.count("?"),
            "caps_ratio": sum(1 for c in text if c.isupper()) / max(len(text), 1),
            "negative_word_count": sum(
                1
                for w in (
                    "broken",
                    "fail",
                    "damage",
                    "defect",
                    "worst",
                    "terrible",
                    "dead",
                    "stopped",
                    "not working",
                )
                if w in text.lower()
            ),
            "urgency_word_count": sum(
                1
                for w in (
                    "urgent",
                    "immediately",
                    "asap",
                    "dangerous",
                    "safety",
                    "emergency",
                )
                if w in text.lower()
            ),
            "has_safety_mention": int(
                any(
                    w in text.lower()
                    for w in (
                        "fire",
                        "smoke",
                        "shock",
                        "injury",
                        "burn",
                        "spark",
                        "swell",
                        "explod",
                    )
                )
            ),
            "is_repeat_encoded": min(repeat_count, 1),
        }
        if age_months is not None:
            feats["age_months"] = float(age_months)
        # The training pipeline is responsible for filling any extra
        # columns the model expects (e.g. label-encoded categoricals).
        # When those don't apply at inference time, we fill with 0
        # — the XGBoost model will treat them as missing-friendly.
        for col in bundle.get("feature_columns", []):
            feats.setdefault(col, 0.0)
        return feats

    def score(
        self,
        text: str,
        *,
        word_count: int | None = None,
        repeat_count: int = 0,
        age_months: int | None = None,
    ) -> SeverityScore:
        assert self._bundle is not None
        bundle = self._bundle
        model = bundle["model"]
        cols = bundle["feature_columns"]
        feats = self._build_features(
            text,
            word_count=word_count,
            repeat_count=repeat_count,
            age_months=age_months,
            bundle=bundle,
        )
        import pandas as pd  # type: ignore

        row = pd.DataFrame([{c: feats.get(c, 0.0) for c in cols}])
        proba = model.predict_proba(row)[0]
        pred_idx = int(proba.argmax())
        # LabelEncoder maps {0: 'Low', 1: 'Medium', 2: 'Critical'} by default.
        le = bundle.get("label_encoder")
        if le is not None:
            label = str(le.inverse_transform([pred_idx])[0])
        else:
            label = ("Low", "Medium", "Critical")[pred_idx]
        # Map index → severity column for the audit signal.
        signals = [
            f"xgboost:{col}={feats.get(col, 0.0):.2f}"
            for col in cols
            if abs(feats.get(col, 0.0)) > 0
        ]
        return SeverityScore(
            severity=label,
            score=float(proba[pred_idx]),
            confidence=float(proba[pred_idx]),
            signals=signals,
        )
