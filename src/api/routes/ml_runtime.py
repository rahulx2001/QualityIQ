"""ML Runtime — public status endpoint.

Tells the dashboard which implementation is currently active on
each seam, and where the artifact lives. Useful for the "what's
running" view and for the operator who just trained a new model
and wants to confirm the factory picked it up.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, Depends

from src.ml_runtime import active_models
from src.ml_runtime.registry import PATHS
from src.security import require_api_key

router = APIRouter(prefix="/api/v1/ml", tags=["ml-runtime"])


@router.get(
    "/status",
    dependencies=[Depends(require_api_key)],
)
def status() -> dict:
    out: dict[str, dict] = {}
    for kind, path in PATHS.items():
        active = active_models().get(kind, "?")
        out[kind] = {
            "active_implementation": active,
            "artifact_path": str(path),
            "artifact_exists": Path(path).exists(),
            "env_override": env_var_for(kind),
        }
    return out


def env_var_for(kind: str) -> str:
    return {
        "severity": "SEVERITY_MODEL_PATH",
        "symptoms": "SYMPTOM_MODEL_DIR",
        "clusters": "CLUSTER_MODEL_PATH",
        "anomaly": "ANOMALY_MODEL_PATH",
        "embeddings": "EMBEDDING_MODEL_DIR",
    }.get(kind, "")
