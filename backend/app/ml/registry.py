"""Model registry lookup and advisory-only ML suggestion inference."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ml.feature_builder import build_single_feature_vector
from app.models.ml import MLModelVersion


def register_model(
    db: Session,
    *,
    model_name: str,
    version: str,
    algorithm: str,
    dataset_size: int,
    mae: float,
    mape: float,
    artifact_path: Optional[str],
    notes: Optional[str] = None,
) -> MLModelVersion:
    """Deactivate previous active versions of model_name and register the new version."""
    existing_active = db.scalars(
        select(MLModelVersion).where(
            MLModelVersion.model_name == model_name,
            MLModelVersion.status == "active",
        )
    ).all()
    for row in existing_active:
        row.status = "archived"

    entry = MLModelVersion(
        model_name=model_name,
        version=version,
        algorithm=algorithm,
        dataset_size=dataset_size,
        mae=mae,
        mape=mape,
        status="active",
        artifact_path=artifact_path,
        notes=notes,
        trained_at=datetime.now(timezone.utc),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_active_model(db: Session, model_name: str = "cost_predictor") -> Optional[MLModelVersion]:
    """Return the latest active MLModelVersion row, if any."""
    return db.scalar(
        select(MLModelVersion)
        .where(MLModelVersion.model_name == model_name, MLModelVersion.status == "active")
        .order_by(MLModelVersion.trained_at.desc())
        .limit(1)
    )


def predict_ml_suggestion(
    db: Session,
    features: Optional[Mapping[str, Any]] = None,
    model_name: str = "cost_predictor",
) -> Dict[str, Any]:
    """Return an advisory ML suggestion if an active model exists; never overrides deterministic estimates."""
    model = get_active_model(db, model_name=model_name)
    if model is None or not model.artifact_path or not Path(model.artifact_path).exists():
        return {
            "available": False,
            "label": "ML suggestion",
            "overrides_deterministic": False,
            "message": "ML model available nahi (Phase 9) — falling back to deterministic costing engine.",
        }

    artifact = json.loads(Path(model.artifact_path).read_text(encoding="utf-8"))
    weights = np.array(artifact["weights"], dtype=np.float64)
    vec = build_single_feature_vector(features or {})
    predicted = max(0.0, float(vec @ weights))
    return {
        "available": True,
        "label": "ML suggestion",
        "overrides_deterministic": False,
        "predicted_cost": round(predicted, 2),
        "model_name": model.model_name,
        "model_version": model.version,
        "dataset_size": model.dataset_size,
        "mae": model.mae,
        "mape": model.mape,
        "message": (
            f"ML suggestion (advisory only, does not override deterministic engine): "
            f"{round(predicted, 2)} (model {model.version}, n={model.dataset_size})."
        ),
    }
