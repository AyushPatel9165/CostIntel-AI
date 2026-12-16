"""Deterministic Ridge regression trainer & MAE/MAPE evaluator for Phase 9."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

import numpy as np
from sqlalchemy.orm import Session

from app.ml.dataset_loader import validate_training_records
from app.ml.feature_builder import FEATURE_NAMES, build_features
from app.ml.registry import register_model

DEFAULT_ARTIFACT_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "ml_models"


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray) -> Tuple[float, float]:
    """Compute MAE and MAPE (in %) safely."""
    errors = np.abs(y_true - y_pred)
    mae = float(np.mean(errors))
    denom = np.where(np.abs(y_true) > 1e-9, np.abs(y_true), 1.0)
    mape = float(np.mean(errors / denom) * 100.0)
    return round(mae, 4), round(mape, 4)


def train_and_evaluate(
    records: Sequence[Mapping[str, Any]],
    *,
    model_name: str = "cost_predictor",
    version: Optional[str] = None,
    alpha: float = 1.0,
    artifact_dir: Optional[Path] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """Validate >=500 non-demo records, train Ridge regressor, evaluate MAE/MAPE, and register."""
    validated = validate_training_records(records)
    X, y = build_features(validated)

    split_idx = max(1, int(len(validated) * 0.8))
    X_train, X_val = X[:split_idx], X[split_idx:]
    y_train, y_val = y[:split_idx], y[split_idx:]
    if len(X_val) == 0:
        X_val, y_val = X_train, y_train

    reg = np.eye(X_train.shape[1], dtype=np.float64)
    reg[0, 0] = 0.0  # Do not regularize bias intercept
    weights = np.linalg.solve(X_train.T @ X_train + alpha * reg, X_train.T @ y_train)

    y_pred = X_val @ weights
    mae, mape = evaluate_predictions(y_val, y_pred)

    resolved_version = version or datetime.now(timezone.utc).strftime("v%Y%m%d%H%M%S")
    target_dir = artifact_dir or DEFAULT_ARTIFACT_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = target_dir / f"{model_name}_{resolved_version}.json"
    payload = {
        "model_name": model_name,
        "version": resolved_version,
        "algorithm": "ridge_regression_numpy",
        "feature_names": FEATURE_NAMES,
        "weights": [float(w) for w in weights],
        "dataset_size": len(validated),
        "mae": mae,
        "mape": mape,
    }
    artifact_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    model_row = None
    if db is not None:
        model_row = register_model(
            db,
            model_name=model_name,
            version=resolved_version,
            algorithm="ridge_regression_numpy",
            dataset_size=len(validated),
            mae=mae,
            mape=mape,
            artifact_path=str(artifact_path),
            notes="Trained only on verified non-demo records (>=500); advisory ML suggestion only.",
        )

    return {
        "status": "trained",
        "model_name": model_name,
        "version": resolved_version,
        "algorithm": "ridge_regression_numpy",
        "dataset_size": len(validated),
        "mae": mae,
        "mape": mape,
        "artifact_path": str(artifact_path),
        "registry_id": str(model_row.id) if model_row is not None else None,
    }
