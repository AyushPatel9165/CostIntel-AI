import ast
from decimal import Decimal
from pathlib import Path
from typing import Dict

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.costing.engine import (
    ConfigItem,
    CostEngineInput,
    MissingRateError,
    RateEntry,
    TaskInput,
    calculate_project_estimate,
)
from app.costing.salary_converter import convert_salary_to_productive_hourly_rate
from app.costing.seed import ensure_phase2_seed_data


def _base_config() -> Dict[str, ConfigItem]:
    items = [
        ("qa_ratio", Decimal("0.15"), "ratio", "15% QA"),
        ("pm_ratio", Decimal("0.12"), "ratio", "12% PM"),
        ("deployment_ratio", Decimal("0.05"), "ratio", "5% Deployment"),
        ("annual_maintenance_ratio", Decimal("0.18"), "ratio", "18% Annual Maint"),
        ("contingency_min", Decimal("0.05"), "ratio", "5% Min contingency"),
        ("contingency_expected", Decimal("0.15"), "ratio", "15% Expected contingency"),
        ("contingency_premium", Decimal("0.25"), "ratio", "25% Premium contingency"),
        ("tax_rate_india_gst", Decimal("0.18"), "ratio", "18% GST"),
        ("scenario_min_hours_factor", Decimal("0.80"), "ratio", "0.80x Min hours"),
        ("scenario_expected_hours_factor", Decimal("1.00"), "ratio", "1.00x Expected hours"),
        ("scenario_premium_hours_factor", Decimal("1.30"), "ratio", "1.30x Premium hours"),
        ("infra_setup_base_amount", Decimal("25000"), "INR", "Infra setup"),
        ("software_licenses_base_amount", Decimal("15000"), "INR", "Licenses"),
        ("third_party_per_integration_amount", Decimal("10000"), "INR", "3rd-party"),
        ("monthly_cloud_base_amount", Decimal("12000"), "INR", "Monthly cloud"),
        ("monthly_apis_base_amount", Decimal("6000"), "INR", "Monthly APIs"),
        ("monthly_subscriptions_base_amount", Decimal("4000"), "INR", "Monthly subs"),
        ("monthly_monitoring_base_amount", Decimal("3000"), "INR", "Monthly monitoring"),
        ("monthly_support_base_amount", Decimal("10000"), "INR", "Monthly support"),
        ("timeline_productive_hours_per_week", Decimal("35.00"), "hours/week", "35 productive hrs/week/person"),
        ("timeline_effective_team_size", Decimal("3.00"), "persons", "3-person effective squad"),
        ("timeline_parallelism_efficiency", Decimal("0.80"), "ratio", "80% parallelism efficiency"),
        ("timeline_min_weeks", Decimal("1.00"), "weeks", "1.0 week minimum floor"),
    ]
    return {k: ConfigItem(key=k, value=v, unit=u, justification=j) for k, v, u, j in items}


def _verified_rates() -> Dict[str, RateEntry]:
    return {
        "backend_dev": RateEntry(
            role_code="backend_dev",
            role_name="Backend Developer",
            hourly_rate=Decimal("800.00"),
            currency="INR",
            source_label="VERIFIED_TEST",
            is_demo=False,
        )
    }


def test_hand_calculated_exact_formula() -> None:
    """100 hrs x 800 = 80,000 dev cost -> verify every formula line for expected scenario."""
    engine_input = CostEngineInput(
        category="API and Backend Development",
        region="India",
        city="Bengaluru",
        rate_type="agency",
        currency="INR",
        explicit_tasks=[
            TaskInput(
                title="Core API",
                role_code="backend_dev",
                estimated_hours=Decimal("100.00"),
                risk_allowance_hours=Decimal("0.00"),
            )
        ],
    )
    out = calculate_project_estimate(
        engine_input=engine_input,
        rates_by_role=_verified_rates(),
        config_map=_base_config(),
    )
    exp = out.scenarios["expected"]
    assert exp.development_cost == Decimal("80000.00")
    assert exp.qa_and_testing == Decimal("12000.00")
    assert exp.project_management == Decimal("9600.00")
    assert exp.deployment == Decimal("4000.00")
    assert exp.infrastructure_setup == Decimal("25000.00")
    assert exp.software_licenses == Decimal("15000.00")
    assert exp.third_party_services == Decimal("10000.00")
    assert exp.subtotal_before_contingency == Decimal("155600.00")
    assert exp.contingency == Decimal("23340.00")
    assert exp.taxable_base == Decimal("178940.00")
    assert exp.applicable_taxes == Decimal("32209.20")
    assert exp.total_project_cost == Decimal("211149.20")
    assert exp.recurring_monthly_cost == Decimal("35000.00")
    assert exp.annual_maintenance == Decimal("14400.00")
    assert exp.annual_cost == Decimal("434400.00")
    assert out.confidence_level == "high"
    assert out.uses_demo_rates is False


def test_deterministic_same_input_same_output() -> None:
    engine_input = CostEngineInput(
        category="AI/ML Development",
        region="India",
        city="Bengaluru",
        rate_type="agency",
        currency="INR",
        explicit_tasks=[
            TaskInput(title="API", role_code="backend_dev", estimated_hours=Decimal("100"))
        ],
    )
    out1 = calculate_project_estimate(
        engine_input=engine_input, rates_by_role=_verified_rates(), config_map=_base_config()
    )
    out2 = calculate_project_estimate(
        engine_input=engine_input, rates_by_role=_verified_rates(), config_map=_base_config()
    )
    assert out1 == out2


def test_scenarios_ordering_min_lt_expected_lt_premium() -> None:
    engine_input = CostEngineInput(
        category="Custom Software Development",
        region="India",
        city="Pune",
        rate_type="agency",
        currency="INR",
        explicit_tasks=[
            TaskInput(
                title="Service",
                role_code="backend_dev",
                estimated_hours=Decimal("100"),
                risk_allowance_hours=Decimal("10"),
            )
        ],
    )
    out = calculate_project_estimate(
        engine_input=engine_input, rates_by_role=_verified_rates(), config_map=_base_config()
    )
    mn = out.scenarios["minimum"]
    ex = out.scenarios["expected"]
    pr = out.scenarios["premium"]
    assert mn.total_project_cost < ex.total_project_cost < pr.total_project_cost
    assert len(mn.assumptions) > 0
    assert len(ex.assumptions) > 0
    assert len(pr.assumptions) > 0


def test_salary_to_productive_hourly_converter() -> None:
    res = convert_salary_to_productive_hourly_rate(
        annual_salary=Decimal("1200000"),
        benefits_multiplier=Decimal("1.20"),
        overhead_multiplier=Decimal("1.15"),
        utilization_rate=Decimal("0.75"),
        annual_working_hours=Decimal("1920"),
    )
    assert res.total_employer_cost == Decimal("1656000.00")
    assert res.productive_hours_per_year == Decimal("1440.00")
    assert res.productive_hourly_rate == Decimal("1150.00")


def test_missing_rate_non_strict_warns_and_never_guesses() -> None:
    engine_input = CostEngineInput(
        category="AI/ML Development",
        region="India",
        city="Jaipur",
        rate_type="agency",
        currency="INR",
        strict_rates=False,
        explicit_tasks=[
            TaskInput(title="AI Task", role_code="ai_engineer", estimated_hours=Decimal("50"))
        ],
    )
    out = calculate_project_estimate(
        engine_input=engine_input, rates_by_role={}, config_map=_base_config()
    )
    assert out.missing_rates == ["ai_engineer"]
    assert out.is_partial is True
    assert out.estimate_status == "partial"
    assert out.confidence_level == "low"
    assert out.data_coverage_pct == Decimal("0.00")
    assert out.scenarios["expected"].wbs_tasks[0].hourly_rate is None
    assert out.scenarios["expected"].wbs_tasks[0].line_cost is None
    assert out.scenarios["expected"].development_cost == Decimal("0.00")
    assert any("PARTIAL ESTIMATE" in w and "Missing regional rates" in w for w in out.warnings)


def test_missing_rate_strict_raises_error() -> None:
    engine_input = CostEngineInput(
        category="AI/ML Development",
        region="India",
        city="Jaipur",
        rate_type="agency",
        currency="INR",
        strict_rates=True,
        explicit_tasks=[
            TaskInput(title="AI Task", role_code="ai_engineer", estimated_hours=Decimal("50"))
        ],
    )
    with pytest.raises(MissingRateError) as exc_info:
        calculate_project_estimate(
            engine_input=engine_input, rates_by_role={}, config_map=_base_config()
        )
    assert "ai_engineer" in exc_info.value.missing_roles


def test_demo_rate_warning_and_low_confidence() -> None:
    demo_rates = {
        "backend_dev": RateEntry(
            role_code="backend_dev",
            role_name="Backend Developer",
            hourly_rate=Decimal("800.00"),
            currency="INR",
            source_label="DEMO - UNVERIFIED",
            is_demo=True,
        )
    }
    engine_input = CostEngineInput(
        category="Web Application Development",
        region="India",
        city="Bengaluru",
        rate_type="agency",
        currency="INR",
        explicit_tasks=[
            TaskInput(title="API", role_code="backend_dev", estimated_hours=Decimal("40"))
        ],
    )
    out = calculate_project_estimate(
        engine_input=engine_input, rates_by_role=demo_rates, config_map=_base_config()
    )
    assert out.uses_demo_rates is True
    assert out.confidence_level == "low"
    assert any("DEMO - UNVERIFIED" in w for w in out.warnings)


def test_api_estimate_creation_and_org_isolation(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)

    reg_a = client.post(
        "/api/v1/auth/register",
        json={
            "email": "est_a@orga.in",
            "password": "StrongPassword123!",
            "full_name": "Owner A",
            "organization_name": "Org Alpha",
            "country": "India",
            "city": "Bengaluru",
        },
    )
    reg_b = client.post(
        "/api/v1/auth/register",
        json={
            "email": "est_b@orgb.in",
            "password": "StrongPassword123!",
            "full_name": "Owner B",
            "organization_name": "Org Beta",
            "country": "India",
            "city": "Mumbai",
        },
    )
    headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    create_res = client.post(
        "/api/v1/estimates",
        headers=headers_a,
        json={
            "project_name": "Support AI System",
            "category": "AI/ML Development",
            "modules": ["RAG Pipeline", "Admin Portal"],
            "integrations": ["CRM"],
            "complexity_level": "medium",
            "security_level": "standard",
            "data_volume": "medium",
            "region": "India",
            "city": "Bengaluru",
            "rate_type": "agency",
            "currency": "INR",
        },
    )
    assert create_res.status_code == 201
    data = create_res.json()
    assert data["uses_demo_rates"] is True
    assert data["confidence_level"] == "low"
    assert (
        data["scenarios"]["minimum"]["total_project_cost"]
        < data["scenarios"]["expected"]["total_project_cost"]
        < data["scenarios"]["premium"]["total_project_cost"]
    )
    assert "qa_ratio" in data["config_snapshot"]
    assert data["config_snapshot"]["qa_ratio"]["justification"]

    est_id = data["id"]
    proj_id = data["project_id"]

    # Org A can fetch its estimate and project estimates
    assert client.get(f"/api/v1/estimates/{est_id}", headers=headers_a).status_code == 200
    assert (
        len(client.get(f"/api/v1/projects/{proj_id}/estimates", headers=headers_a).json()) == 1
    )

    # Org B is blocked (404)
    assert client.get(f"/api/v1/estimates/{est_id}", headers=headers_b).status_code == 404
    assert (
        client.get(f"/api/v1/projects/{proj_id}/estimates", headers=headers_b).status_code == 404
    )


def test_hand_calculated_timeline_effort_vs_critical_path(db_session: Session) -> None:
    from app.models.costing import EstimationConfig
    from sqlalchemy import select

    ensure_phase2_seed_data(db_session)
    db_session.commit()
    cfg = _base_config()
    rates = _verified_rates()

    # Case A: 3 independent 100h tasks across 3 distinct roles (total=300h, critical_path=100h)
    # effort_weeks = 300 / (35 * 3 * 0.80 = 84) = 3.57; critical_path = 100 / 35 = 2.86 -> 3.57w
    parallel_tasks = [
        TaskInput(title="Task A", role_code="backend_dev", estimated_hours=Decimal("100")),
        TaskInput(title="Task B", role_code="frontend_dev", estimated_hours=Decimal("100")),
        TaskInput(title="Task C", role_code="qa_engineer", estimated_hours=Decimal("100")),
    ]
    out_parallel = calculate_project_estimate(
        engine_input=CostEngineInput(
            category="SaaS Development",
            region="India",
            city="Bengaluru",
            rate_type="agency",
            currency="INR",
            explicit_tasks=parallel_tasks,
        ),
        rates_by_role=rates,
        config_map=cfg,
    )
    assert out_parallel.scenarios["expected"].timeline_weeks == Decimal("3.57")

    # Case B: 3 sequential dependent 100h tasks (total=300h, critical_path=300h)
    # effort_weeks = 3.57; critical_path = 300 / 35 = 8.57 -> 8.57w
    sequential_tasks = [
        TaskInput(title="Step 1", role_code="backend_dev", estimated_hours=Decimal("100")),
        TaskInput(
            title="Step 2",
            role_code="backend_dev",
            estimated_hours=Decimal("100"),
            dependencies=["Step 1"],
        ),
        TaskInput(
            title="Step 3",
            role_code="backend_dev",
            estimated_hours=Decimal("100"),
            dependencies=["Step 2"],
        ),
    ]
    out_seq = calculate_project_estimate(
        engine_input=CostEngineInput(
            category="SaaS Development",
            region="India",
            city="Bengaluru",
            rate_type="agency",
            currency="INR",
            explicit_tasks=sequential_tasks,
        ),
        rates_by_role=rates,
        config_map=cfg,
    )
    assert out_seq.scenarios["expected"].timeline_weeks == Decimal("8.57")

    # Verify estimation_config DB table has all 4 timeline keys with justifications
    for key in (
        "timeline_productive_hours_per_week",
        "timeline_effective_team_size",
        "timeline_parallelism_efficiency",
        "timeline_min_weeks",
    ):
        row = db_session.scalar(select(EstimationConfig).where(EstimationConfig.config_key == key))
        assert row is not None
        assert row.justification
        assert key in out_seq.config_snapshot


def test_no_llm_or_random_imports_in_costing_module() -> None:
    forbidden = {"openai", "anthropic", "google", "gemini", "langchain", "langgraph", "random", "secrets"}
    costing_dir = Path(__file__).resolve().parent.parent / "app" / "costing"
    for py_file in costing_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top_mod = alias.name.split(".")[0].lower()
                    assert top_mod not in forbidden, f"Forbidden import {alias.name} in {py_file.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_mod = node.module.split(".")[0].lower()
                assert top_mod not in forbidden, f"Forbidden import {node.module} in {py_file.name}"


def test_data_engineering_wbs_includes_etl_task_even_on_low_volume() -> None:
    from app.costing.wbs import build_deterministic_wbs

    tasks = build_deterministic_wbs(
        category="Data Engineering",
        modules=[],
        complexity_level="medium",
        integrations=[],
        security_level="standard",
        data_volume="low",
    )
    titles = [t.title for t in tasks]
    roles = [t.role_code for t in tasks]
    assert "Data Engineering, ETL Pipeline & Performance Tuning" in titles
    assert "data_engineer" in roles



def test_same_role_tasks_and_uncalibrated_heuristic_warning() -> None:
    """3 tasks x 110.88h = 332.64h on one role must not assume 3 parallel devs (3.96w);
    role bottleneck = 332.64 / 35 = 9.50 weeks, and UNCALIBRATED HEURISTIC warning appears.
    """
    rates = _verified_rates()
    cfg = _base_config()
    tasks = [
        TaskInput("Task A", "backend_dev", Decimal("110.88"), "medium", Decimal("0")),
        TaskInput("Task B", "backend_dev", Decimal("110.88"), "medium", Decimal("0")),
        TaskInput("Task C", "backend_dev", Decimal("110.88"), "medium", Decimal("0")),
    ]
    out = calculate_project_estimate(
        engine_input=CostEngineInput(
            category="SaaS Development",
            region="India",
            city="Bengaluru",
            rate_type="agency",
            currency="INR",
            explicit_tasks=tasks,
        ),
        rates_by_role=rates,
        config_map=cfg,
    )
    exp = out.scenarios["expected"]
    assert exp.total_hours == Decimal("332.64")
    # 1 active role -> role_bottleneck = 332.64 / 35 = 9.50 weeks (never 3.96w)
    assert exp.timeline_weeks == Decimal("9.50")
    assert any("UNCALIBRATED HEURISTIC" in w for w in out.warnings)
    assert any("UNCALIBRATED HEURISTIC" in a for a in exp.assumptions)
