"""Phase 9 ML training, evaluation, and model registry (suggestion-only)."""

from app.ml.dataset_loader import (
    MIN_REAL_RECORDS,
    TrainingBlockedError,
    load_training_dataset,
    validate_training_records,
)
from app.ml.feature_builder import FEATURE_NAMES, build_features, build_single_feature_vector
from app.ml.registry import get_active_model, predict_ml_suggestion, register_model
from app.ml.trainer import evaluate_predictions, train_and_evaluate

__all__ = [
    "FEATURE_NAMES",
    "MIN_REAL_RECORDS",
    "TrainingBlockedError",
    "build_features",
    "build_single_feature_vector",
    "evaluate_predictions",
    "get_active_model",
    "load_training_dataset",
    "predict_ml_suggestion",
    "register_model",
    "train_and_evaluate",
    "validate_training_records",
]
