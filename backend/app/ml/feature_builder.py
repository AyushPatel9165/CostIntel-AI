"""Deterministic numeric feature engineering for Phase 9 ML models."""

from __future__ import annotations

from typing import Any, Mapping, Sequence, Tuple

import numpy as np

FEATURE_NAMES = [
    "bias",
    "module_count",
    "integration_count",
    "complexity_score",
    "security_score",
]

_COMPLEXITY_MAP = {
    "low": 1.0,
    "medium": 2.0,
    "high": 3.0,
    "enterprise": 4.0,
}

_SECURITY_MAP = {
    "basic": 1.0,
    "standard": 2.0,
    "high": 3.0,
    "regulated": 4.0,
}


def build_single_feature_vector(record: Mapping[str, Any]) -> np.ndarray:
    """Convert a single structured project feature dict into a 1D numpy vector."""
    module_count = float(record.get("module_count", 0) or 0)
    integration_count = float(record.get("integration_count", 0) or 0)
    comp_raw = str(record.get("complexity", "medium")).strip().lower()
    sec_raw = str(record.get("security_level", "standard")).strip().lower()
    complexity_score = _COMPLEXITY_MAP.get(comp_raw, float(record.get("complexity_score", 2.0) or 2.0))
    security_score = _SECURITY_MAP.get(sec_raw, float(record.get("security_score", 2.0) or 2.0))
    return np.array(
        [1.0, module_count, integration_count, complexity_score, security_score],
        dtype=np.float64,
    )


def build_features(records: Sequence[Mapping[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
    """Build feature matrix X and target vector y from validated records."""
    X = np.vstack([build_single_feature_vector(r) for r in records])
    y = np.array([float(r["target_cost"]) for r in records], dtype=np.float64)
    return X, y
