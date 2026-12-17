"""Phase 9 ML pipeline, training guard, model registry, and chatbot fallback tests."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.chatbot.graph import run_consultant_graph
from app.ml.dataset_loader import MIN_REAL_RECORDS, TrainingBlockedError, load_training_dataset, validate_training_records
from app.ml.registry import get_active_model, predict_ml_suggestion
from app.ml.trainer import train_and_evaluate
from app.models.organization import Organization
from app.models.user import User, UserRole


def _seed_user(db_session: Session) -> User:
    org = Organization(name="Phase9 ML Org", slug=f"p9-org-{uuid.uuid4().hex[:6]}")
    db_session.add(org)
    db_session.flush()
    user = User(
        email=f"p9-user-{uuid.uuid4().hex[:6]}@example.com",
        hashed_password="hashed",
        full_name="Phase9 User",
        role=UserRole.MEMBER,
        organization_id=org.id,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _make_synthetic_test_records(count: int, *, is_demo: bool = False) -> list[dict]:
    records = []
    for i in range(count):
        modules = (i % 8) + 1
        integrations = (i % 4) + 1
        comp = ["low", "medium", "high", "enterprise"][i % 4]
        sec = ["basic", "standard", "high", "regulated"][i % 4]
        target = 100000.0 + modules * 25000.0 + integrations * 15000.0
        records.append(
            {
                "is_demo": is_demo,
                "module_count": modules,
                "integration_count": integrations,
                "complexity": comp,
                "security_level": sec,
                "target_cost": target,
            }
        )
    return records


def test_training_blocked_when_fewer_than_500_records() -> None:
    records = _make_synthetic_test_records(MIN_REAL_RECORDS - 1, is_demo=False)
    with pytest.raises(TrainingBlockedError, match="blocked: insufficient real records"):
        validate_training_records(records)


def test_training_blocked_when_demo_rows_present() -> None:
    records = _make_synthetic_test_records(MIN_REAL_RECORDS, is_demo=False)
    records[0]["is_demo"] = True
    with pytest.raises(TrainingBlockedError, match="blocked: demo record"):
        validate_training_records(records)


def test_load_training_dataset_blocks_on_empty_db(db_session: Session) -> None:
    with pytest.raises(TrainingBlockedError, match="blocked: insufficient real records"):
        load_training_dataset(db_session)


def test_train_evaluate_and_register_model_with_500_non_demo_records(
    db_session: Session, tmp_path: Path
) -> None:
    records = _make_synthetic_test_records(MIN_REAL_RECORDS, is_demo=False)
    result = train_and_evaluate(
        records,
        model_name="cost_predictor",
        version="v-test-1",
        artifact_dir=tmp_path,
        db=db_session,
    )
    assert result["status"] == "trained"
    assert result["dataset_size"] == MIN_REAL_RECORDS
    assert result["mae"] >= 0.0
    assert result["mape"] >= 0.0
    assert Path(result["artifact_path"]).exists()

    active = get_active_model(db_session, "cost_predictor")
    assert active is not None
    assert active.version == "v-test-1"
    assert active.dataset_size == MIN_REAL_RECORDS


def test_chatbot_ml_node_falls_back_when_no_model_registered(db_session: Session) -> None:
    user = _seed_user(db_session)
    state = run_consultant_graph(
        db_session, user=user, project=None, user_message="Run ML prediction"
    )
    assert "ML model available nahi" in state["final_response"]
    assert "Phase 9" in state["final_response"]
    assert state["tool_outputs"]["ml_prediction"]["available"] is False


def test_ml_suggestion_never_overrides_deterministic_estimate(
    db_session: Session, tmp_path: Path
) -> None:
    user = _seed_user(db_session)
    records = _make_synthetic_test_records(MIN_REAL_RECORDS, is_demo=False)
    train_and_evaluate(
        records,
        model_name="cost_predictor",
        version="v-test-2",
        artifact_dir=tmp_path,
        db=db_session,
    )

    suggestion = predict_ml_suggestion(
        db_session,
        features={"module_count": 4, "integration_count": 2, "complexity": "medium", "security_level": "standard"},
    )
    assert suggestion["available"] is True
    assert suggestion["label"] == "ML suggestion"
    assert suggestion["overrides_deterministic"] is False

    state = run_consultant_graph(
        db_session, user=user, project=None, user_message="Run ML prediction"
    )
    assert "ML suggestion" in state["final_response"]
    assert "never overrides deterministic" in state["final_response"]


def test_admin_overview_reports_non_demo_ml_readiness_count(client) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"ml-admin-{uuid.uuid4().hex[:6]}@example.com",
            "password": "ml-admin-password-123",
            "full_name": "ML Admin",
            "organization_name": "ML Readiness Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    res = client.get("/api/v1/admin/overview", headers=headers)
    assert res.status_code == 200
    ml_status = res.json()["ml_models_status"]
    assert ml_status["target_records"] == 500
    assert ml_status["non_demo_records_count"] == 0
    assert "insufficient data (target 500)" in ml_status["message"]
