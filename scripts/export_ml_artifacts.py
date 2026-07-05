"""Export ML artifacts from the v2_ml notebooks into the runtime format.

This is the *only* bridge between the user's training notebooks
(`severity_prediction.ipynb`, `clustering.ipynb`, etc.) and the
agent runtime. The script reads the trained model + feature
pipeline outputs, then writes artifacts in the exact format the
`src.ml_runtime.registry` factory expects.

USAGE (from the project root, after running your training notebook):

    # 1. After your severity notebook saves `models/severity_xgb_raw/...`,
    #    run this to produce the runtime artifact:
    python scripts/export_ml_artifacts.py severity \\
        --model models/severity_xgb_raw/xgb.json \\
        --encoder models/severity_xgb_raw/label_encoder.joblib \\
        --features models/severity_xgb_raw/feature_columns.json \\
        --output models/severity_xgb.joblib

    # 2. Restart the API. The factory picks up the new artifact
    #    automatically; no agent code changes.

SUPPORTED EXPORTS:

    severity    → models/severity_xgb.joblib         (XGBoost classifier)
    embeddings  → models/embeddings/                 (sentence-transformer dir)
    clusters    → models/cluster_dbscan.joblib       (DBSCAN bundle)
    anomaly     → models/anomaly_iforest.joblib      (IsolationForest bundle)
    symptoms    → models/symptom_classifier/         (sentence-transformer + head)

Each subcommand is a no-op if its argument is missing — the factory
just falls back to rules. That's the point: ML is opt-in per seam.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("export_ml_artifacts")


def export_severity(args: argparse.Namespace) -> int:
    """Bundle a trained XGBClassifier into the runtime artifact.

    The bundle dict matches the contract in
    `src.ml_runtime.severity.xgboost.XGBoostSeverityScorer`.
    """
    import joblib  # type: ignore

    try:
        from xgboost import XGBClassifier  # type: ignore
    except ImportError as e:
        logger.error("xgboost is required: %s", e)
        return 2
    model = XGBClassifier()
    model.load_model(args.model)
    encoder = joblib.load(args.encoder) if args.encoder else None
    feature_columns = (
        json.loads(Path(args.features).read_text()) if args.features else None
    )
    bundle = {
        "model": model,
        "label_encoder": encoder,
        "feature_columns": feature_columns or [],
        "metadata": {
            "trained_on": datetime_iso_now(),
            "n_samples": getattr(model, "n_features_in_", None),
            "metrics": json.loads(Path(args.metrics).read_text())
            if args.metrics
            else {},
        },
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out)
    logger.info("wrote %s (%s)", out, model.__class__.__name__)
    return 0


def export_anomaly(args: argparse.Namespace) -> int:
    """Bundle a fitted IsolationForest into the runtime artifact."""
    import joblib  # type: ignore

    model = joblib.load(args.model)
    feature_columns = (
        json.loads(Path(args.features).read_text()) if args.features else None
    )
    bundle = {
        "model": model,
        "feature_columns": feature_columns or [],
        "metadata": {
            "trained_on": datetime_iso_now(),
            "n_samples": len(getattr(model, "offset_", [])) or None,
            "contamination": getattr(model, "contamination", None),
        },
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out)
    logger.info("wrote %s (%s)", out, model.__class__.__name__)
    return 0


def export_clusters(args: argparse.Namespace) -> int:
    """Bundle a fitted DBSCAN + its training embeddings + label map.

    The runtime path (DBSCANClusterGrouper.assign_batch) does nearest-
    centroid assignment from the stored training embeddings — DBSCAN
    itself doesn't generalize to unseen points without re-fit.
    """
    import joblib  # type: ignore
    import numpy as np  # type: ignore

    bundle = {
        "dbscan": joblib.load(args.model),
        "train_embeddings": np.asarray(np.load(args.embeddings))
        if args.embeddings
        else None,
        "train_labels": (
            json.loads(Path(args.labels).read_text()) if args.labels else None
        ),
        "label_per_id": (
            json.loads(Path(args.label_per_id).read_text()) if args.label_per_id else {}
        ),
        "metadata": {
            "trained_on": datetime_iso_now(),
            "n_samples": args.n_samples,
            "eps": args.eps,
            "min_samples": args.min_samples,
        },
    }
    if bundle["train_embeddings"] is None or bundle["train_labels"] is None:
        logger.error(
            "DBSCAN bundle needs --embeddings (.npy) and --labels (.json). "
            "Without them, the runtime cannot do nearest-centroid assignment."
        )
        return 2
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out)
    logger.info("wrote %s", out)
    return 0


def export_embeddings(args: argparse.Namespace) -> int:
    """Copy a sentence-transformer model into models/embeddings/.

    Easiest way:  sentence-transformers download from HF directly.
    This command just verifies the destination works.
    """
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
    except ImportError:
        logger.error("sentence-transformers is required")
        return 2
    model = SentenceTransformer(args.model_name)
    model.save(str(out))
    logger.info("saved %s into %s", args.model_name, out)
    return 0


def export_symptoms(args: argparse.Namespace) -> int:
    """Bundle a sentence-transformer + a sklearn head into the runtime dir."""
    import joblib  # type: ignore

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
    except ImportError:
        logger.error("sentence-transformers is required")
        return 2
    encoder = SentenceTransformer(args.model_name)
    encoder.save(str(out))
    labels = json.loads(Path(args.labels).read_text()) if args.labels else []
    (out / "labels.json").write_text(json.dumps(labels))
    if args.head:
        head = joblib.load(args.head)
        joblib.dump(head, out / "head.joblib")
    if args.component_map:
        cm = json.loads(Path(args.component_map).read_text())
        (out / "component_map.json").write_text(json.dumps(cm))
    logger.info("wrote symptom classifier to %s", out)
    return 0


def datetime_iso_now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("severity", help="Bundle an XGBoost severity model")
    s.add_argument(
        "--model", required=True, help="Path to the .json / .model XGBoost file"
    )
    s.add_argument("--encoder", help="Path to the LabelEncoder .joblib")
    s.add_argument("--features", help="Path to feature_columns.json")
    s.add_argument("--metrics", help="Path to metrics.json (optional)")
    s.add_argument("--output", required=True, help="Runtime artifact path")
    s.set_defaults(func=export_severity)

    a = sub.add_parser("anomaly", help="Bundle an IsolationForest model")
    a.add_argument("--model", required=True)
    a.add_argument("--features", help="Path to feature_columns.json")
    a.add_argument("--output", required=True)
    a.set_defaults(func=export_anomaly)

    c = sub.add_parser("clusters", help="Bundle a DBSCAN model")
    c.add_argument("--model", required=True, help="Path to the fitted DBSCAN .joblib")
    c.add_argument("--embeddings", help="Path to .npy with training embeddings")
    c.add_argument("--labels", help="Path to JSON list of cluster labels per row")
    c.add_argument("--label-per-id", help="Path to JSON dict {cluster_id: human_label}")
    c.add_argument("--n-samples", type=int, default=None)
    c.add_argument("--eps", type=float, default=None)
    c.add_argument("--min-samples", type=int, default=None)
    c.add_argument("--output", required=True)
    c.set_defaults(func=export_clusters)

    e = sub.add_parser(
        "embeddings", help="Save a sentence-transformer into models/embeddings"
    )
    e.add_argument("--model-name", default="all-MiniLM-L6-v2")
    e.add_argument("--output", required=True)
    e.set_defaults(func=export_embeddings)

    y = sub.add_parser("symptoms", help="Bundle a symptom classifier (encoder + head)")
    y.add_argument("--model-name", default="all-MiniLM-L6-v2")
    y.add_argument("--labels", required=True, help="Path to labels.json")
    y.add_argument("--head", help="Path to head.joblib")
    y.add_argument("--component-map", help="Path to component_map.json")
    y.add_argument("--output", required=True)
    y.set_defaults(func=export_symptoms)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
