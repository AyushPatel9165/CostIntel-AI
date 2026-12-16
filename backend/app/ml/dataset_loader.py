"""Dataset loader and strict non-demo / minimum-record training guards."""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.costing import CostEstimate, ProjectRequirement

MIN_REAL_RECORDS = 500


class TrainingBlockedError(ValueError):
    """Raised when ML training is blocked due to demo data or insufficient real records."""


def validate_training_records(records: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """Block training if any row is marked is_demo=True or if fewer than 500 real records exist."""
    validated: List[Dict[str, Any]] = []
    for idx, rec in enumerate(records):
        if bool(rec.get("is_demo", False)):
            raise TrainingBlockedError(
                f"blocked: demo record at index {idx} (is_demo=True) is not allowed in ML training"
            )
        validated.append(dict(rec))

    if len(validated) < MIN_REAL_RECORDS:
        raise TrainingBlockedError(
            f"blocked: insufficient real records for ML training ({len(validated)} < {MIN_REAL_RECORDS})"
        )
    return validated


def load_training_dataset(db: Session) -> List[Dict[str, Any]]:
    """Load non-demo historical estimates from DB and enforce Phase 9 training guards."""
    rows = db.execute(
        select(CostEstimate, ProjectRequirement)
        .join(ProjectRequirement, CostEstimate.requirement_id == ProjectRequirement.id, isouter=True)
        .where(CostEstimate.uses_demo_rates.is_(False))
    ).all()

    records: List[Dict[str, Any]] = []
    for est, req in rows:
        modules = req.modules_json if (req and isinstance(req.modules_json, list)) else []
        integrations = req.integrations_json if (req and isinstance(req.integrations_json, list)) else []
        complexity = (req.complexity_level if req else "medium") or "medium"
        security = (req.security_level if req else "standard") or "standard"
        records.append(
            {
                "is_demo": bool(est.uses_demo_rates),
                "module_count": len(modules),
                "integration_count": len(integrations),
                "complexity": complexity,
                "security_level": security,
                "target_cost": float(est.expected_cost),
            }
        )

    return validate_training_records(records)
