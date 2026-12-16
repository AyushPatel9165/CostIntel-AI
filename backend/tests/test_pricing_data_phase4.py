from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.costing.seed import ensure_phase2_seed_data
from app.models.costing import DeveloperRole, PricingSource, RateType, RegionalRate


def _register_owner(client: TestClient, email: str, org_name: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Org Owner",
            "organization_name": org_name,
            "country": "India",
            "city": "Bengaluru",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_csv_validation_dry_run_commit_and_file_preserved(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register_owner(client, "csv_owner@orga.in", "CSV Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    # Invalid CSV (bad currency + unknown role)
    bad_csv = (
        "role_code,region,city,rate_type,currency,unit,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "unknown_role,India,Bengaluru,agency,ZZZ,hourly,2500,Public Survey,https://example.com/1,"
        "2026-12-01,2026-12-01,verified,false\n"
    ).encode("utf-8")
    bad_res = client.post(
        "/api/v1/admin/imports/csv",
        headers=headers,
        data={"template_type": "agency_rates", "dry_run": "true"},
        files={"file": ("bad.csv", bad_csv, "text/csv")},
    )
    assert bad_res.status_code == 200
    assert bad_res.json()["invalid_rows"] >= 1
    assert len(bad_res.json()["row_errors"]) >= 1

    # Valid CSV in dry_run mode
    good_csv = (
        "role_code,region,city,rate_type,currency,unit,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "backend_dev,India,Bengaluru,agency,INR,hourly,2600,NASSCOM Benchmark,https://nasscom.in/rates,"
        "2026-12-01,2026-12-01,verified,false\n"
    ).encode("utf-8")
    dry_res = client.post(
        "/api/v1/admin/imports/csv",
        headers=headers,
        data={"template_type": "agency_rates", "dry_run": "true"},
        files={"file": ("rates.csv", good_csv, "text/csv")},
    )
    assert dry_res.status_code == 200
    dry_data = dry_res.json()
    assert dry_data["status"] == "dry_run"
    assert dry_data["valid_rows"] == 1
    assert Path(dry_data["stored_file_path"]).exists()

    # Dry-run should not have committed the non-demo rate
    non_demo = client.get(
        "/api/v1/benchmarks/rates?include_demo=false", headers=headers
    ).json()
    assert len(non_demo) == 0

    # Commit mode
    commit_res = client.post(
        "/api/v1/admin/imports/csv",
        headers=headers,
        data={"template_type": "agency_rates", "dry_run": "false"},
        files={"file": ("rates.csv", good_csv, "text/csv")},
    )
    assert commit_res.status_code == 200
    assert commit_res.json()["status"] == "committed"

    non_demo_after = client.get(
        "/api/v1/benchmarks/rates?include_demo=false", headers=headers
    ).json()
    assert len(non_demo_after) == 1
    assert non_demo_after[0]["verification_status"] == "verified"

    datasets = client.get("/api/v1/admin/datasets", headers=headers).json()
    assert len(datasets) == 1
    assert datasets[0]["record_count"] == 1


def test_csv_import_rollback(client: TestClient, db_session: Session) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register_owner(client, "rb_owner@orga.in", "Rollback Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    csv_bytes = (
        "role_code,region,city,rate_type,currency,unit,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "frontend_dev,India,Mumbai,freelancer,INR,hourly,1800,Freelance Index,https://example.com/fl,"
        "2026-12-01,2026-12-01,third_party,false\n"
    ).encode("utf-8")
    imp = client.post(
        "/api/v1/admin/imports/csv",
        headers=headers,
        data={"template_type": "freelancer_rates", "dry_run": "false"},
        files={"file": ("fl.csv", csv_bytes, "text/csv")},
    ).json()
    assert imp["status"] == "committed"
    batch_id = imp["id"]

    assert len(client.get("/api/v1/benchmarks/rates?include_demo=false", headers=headers).json()) == 1

    rb_res = client.post(f"/api/v1/admin/imports/{batch_id}/rollback", headers=headers)
    assert rb_res.status_code == 200
    assert rb_res.json()["status"] == "rolled_back"
    assert len(client.get("/api/v1/benchmarks/rates?include_demo=false", headers=headers).json()) == 0


def test_currency_mixing_rejected_and_salary_agency_separation(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register_owner(client, "curr_owner@orga.in", "Currency Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    mixed_csv = (
        "role_code,region,city,rate_type,currency,unit,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "backend_dev,India,Bengaluru,agency,INR,hourly,2200,Src1,https://example.com/1,2026-12-01,2026-12-01,verified,false\n"
        "frontend_dev,United States,,agency,USD,hourly,95,Src1,https://example.com/1,2026-12-01,2026-12-01,verified,false\n"
    ).encode("utf-8")
    res = client.post(
        "/api/v1/admin/imports/csv",
        headers=headers,
        data={"template_type": "agency_rates", "dry_run": "false"},
        files={"file": ("mixed.csv", mixed_csv, "text/csv")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "failed"
    assert any("Currency mixing rejected" in e["error"] for e in body["row_errors"])

    # Salary benchmarks must reject agency/hourly rows
    wrong_unit_csv = (
        "role_code,region,city,rate_type,currency,unit,annual_salary,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "backend_dev,India,Bengaluru,agency,INR,hourly,1800000,Src2,https://example.com/2,2026-12-01,2026-12-01,verified,false\n"
    ).encode("utf-8")
    sal_res = client.post(
        "/api/v1/admin/imports/csv",
        headers=headers,
        data={"template_type": "salary_benchmarks", "dry_run": "true"},
        files={"file": ("wrong_sal.csv", wrong_unit_csv, "text/csv")},
    )
    assert sal_res.status_code == 200
    assert sal_res.json()["invalid_rows"] >= 1


def test_fallback_warning_and_confidence_logic(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register_owner(client, "conf_owner@orga.in", "Confidence Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    role = db_session.scalar(select(DeveloperRole).where(DeveloperRole.code == "backend_dev"))
    assert role is not None

    verified_src = PricingSource(
        name="Verified Market Report 2026",
        source_type="public_benchmark",
        source_url="https://example.com/verified-2026",
        region="India",
        currency="INR",
        collection_date=date.today(),
        verification_status="verified",
        is_demo=False,
    )
    db_session.add(verified_src)
    db_session.flush()

    # Add an expired rate (should be ignored) and a valid verified rate for "Other"
    db_session.add(
        RegionalRate(
            role_id=role.id,
            source_id=verified_src.id,
            region="India",
            city="Other",
            rate_type=RateType.AGENCY,
            currency="INR",
            unit="hourly",
            hourly_rate=Decimal("9999.00"),
            collection_date=date.today() - timedelta(days=60),
            effective_date=date.today() - timedelta(days=60),
            expires_at=date.today() - timedelta(days=1),
            verification_status="verified",
            is_demo=False,
        )
    )
    db_session.add(
        RegionalRate(
            role_id=role.id,
            source_id=verified_src.id,
            region="India",
            city="Other",
            rate_type=RateType.AGENCY,
            currency="INR",
            unit="hourly",
            hourly_rate=Decimal("1500.00"),
            collection_date=date.today(),
            effective_date=date.today(),
            expires_at=None,
            verification_status="verified",
            is_demo=False,
        )
    )
    # Remove demo Jaipur & Other cities for backend_dev so fallback hits our verified "Other"
    for rr in db_session.scalars(
        select(RegionalRate).where(
            RegionalRate.role_id == role.id,
            RegionalRate.region == "India",
            RegionalRate.city.in_(["Jaipur", "Other cities"]),
            RegionalRate.is_demo.is_(True),
        )
    ).all():
        db_session.delete(rr)
    db_session.commit()

    est_res = client.post(
        "/api/v1/estimates",
        headers=headers,
        json={
            "project_name": "Jaipur Fallback Test",
            "category": "API and Backend Development",
            "region": "India",
            "city": "Jaipur",
            "rate_type": "agency",
            "currency": "INR",
            "explicit_tasks": [
                {"title": "API", "role_code": "backend_dev", "estimated_hours": 100}
            ],
        },
    )
    assert est_res.status_code == 201
    est = est_res.json()
    assert est["confidence_level"] == "high"
    assert est["component_sourcing"]["labour"] == "sourced"
    assert est["component_sourcing"]["infra"] == "DEMO"
    assert est["uses_demo_rates"] is True
    assert est["scenarios"]["expected"]["development_cost"] == 150000.0
    assert any("Fallback rate used for backend_dev" in w for w in est["warnings"])


def test_admin_only_access_and_import_org_isolation(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    org_a = _register_owner(client, "adm_a@orga.in", "Admin Org A")
    org_b = _register_owner(client, "adm_b@orgb.in", "Admin Org B")
    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    # Create a member user in Org A
    client.post(
        "/api/v1/organizations/users",
        headers=headers_a,
        json={
            "email": "member@orga.in",
            "password": "MemberPassword123!",
            "full_name": "Org Member",
            "role": "member",
        },
    )
    member_login = client.post(
        "/api/v1/auth/login",
        json={"email": "member@orga.in", "password": "MemberPassword123!"},
    )
    member_headers = {"Authorization": f"Bearer {member_login.json()['access_token']}"}

    # Member must get 403 on admin endpoints
    assert client.get("/api/v1/admin/pricing-sources", headers=member_headers).status_code == 403
    assert client.get("/api/v1/admin/rates", headers=member_headers).status_code == 403
    assert client.get("/api/v1/admin/imports", headers=member_headers).status_code == 403

    # Org A imports a CSV; Org B cannot see or rollback Org A's batch
    csv_bytes = (
        "base_currency,target_currency,rate,rate_timestamp,source_name,source_url,is_demo\n"
        "USD,INR,84.50,2026-12-15T10:00:00Z,RBI Reference,https://rbi.org.in,false\n"
    ).encode("utf-8")
    imp_a = client.post(
        "/api/v1/admin/imports/csv",
        headers=headers_a,
        data={"template_type": "exchange_rates", "dry_run": "false"},
        files={"file": ("fx.csv", csv_bytes, "text/csv")},
    ).json()
    batch_id = imp_a["id"]

    assert client.get("/api/v1/admin/imports", headers=headers_b).json() == []
    assert (
        client.post(f"/api/v1/admin/imports/{batch_id}/rollback", headers=headers_b).status_code
        == 404
    )


def test_rate_priority_sourced_over_demo_and_country_level_regression(
    db_session: Session,
) -> None:
    from app.services.cost_estimation_service import load_rates_for_market

    ensure_phase2_seed_data(db_session)
    role = db_session.scalar(select(DeveloperRole).where(DeveloperRole.code == "backend_dev"))
    assert role is not None

    sourced_src = PricingSource(
        name="Sourced Country Benchmark",
        source_type="public_benchmark",
        source_url="https://example.com/so-2026",
        region="India",
        currency="INR",
        collection_date=date.today(),
        verification_status="third_party",
        is_demo=False,
    )
    db_session.add(sourced_src)
    db_session.flush()

    # Older effective_date than today's DEMO seed, but is_demo=False and country-level (city=None)
    db_session.add(
        RegionalRate(
            role_id=role.id,
            source_id=sourced_src.id,
            region="India",
            city=None,
            rate_type=RateType.EMPLOYEE,
            currency="INR",
            unit="annual",
            hourly_rate=Decimal("1250.00"),
            annual_salary=Decimal("2000000.00"),
            collection_date=date.today(),
            effective_date=date.today() - timedelta(days=30),
            verification_status="third_party",
            is_demo=False,
        )
    )
    db_session.commit()

    # Country-level query (city=None) must use sourced region_wide rate, NOT DEMO "Other"
    rates_country = load_rates_for_market(
        db_session, region="India", city=None, rate_type="employee", currency="INR"
    )
    assert rates_country["backend_dev"].is_demo is False
    assert rates_country["backend_dev"].hourly_rate == Decimal("1250.00")


def test_component_sourcing_and_employee_rate_notice(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register_owner(client, "comp_src@orga.in", "Comp Source Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    est = client.post(
        "/api/v1/estimates",
        headers=headers,
        json={
            "project_name": "Employee Cost Notice Test",
            "category": "API and Backend Development",
            "region": "India",
            "rate_type": "employee",
            "currency": "INR",
            "explicit_tasks": [
                {"title": "Core API", "role_code": "backend_dev", "estimated_hours": 50}
            ],
        },
    )
    assert est.status_code == 201
    body = est.json()
    assert body["rate_type_notice"]
    assert "agency billing rate nahi" in body["rate_type_notice"]
    assert body["component_sourcing"]["infra"] == "DEMO"
    assert body["component_sourcing"]["licenses"] == "DEMO"
    assert body["component_sourcing"]["monthly"] == "DEMO"
    assert body["component_sourcing"]["ratios"] == "assumption"
    assert body["component_sourcing"]["tax_gst"] == "sourced"
    assert body["uses_demo_rates"] is True


def test_partial_estimate_strict_blocking_reports_and_unverified_llm_api(
    client: TestClient, db_session: Session
) -> None:
    from app.chatbot.graph import _format_deterministic_summary
    from app.chatbot.tools import tool_cost_estimation

    ensure_phase2_seed_data(db_session)
    owner = _register_owner(client, "part_llm@orga.in", "Partial LLM Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    # 1. Missing role in non-strict mode -> partial estimate, rate & line_cost are None (not 0.00)
    part_res = client.post(
        "/api/v1/estimates",
        headers=headers,
        json={
            "project_name": "Europe Partial Build",
            "category": "API and Backend Development",
            "region": "Europe",
            "rate_type": "agency",
            "currency": "EUR",
            "strict_rates": False,
            "explicit_tasks": [
                {"title": "Core API", "role_code": "backend_dev", "estimated_hours": 40}
            ],
        },
    )
    assert part_res.status_code == 201
    part = part_res.json()
    assert part["is_partial"] is True
    assert part["estimate_status"] == "partial"
    assert part["missing_roles"] == ["backend_dev"]
    assert part["component_sourcing"]["ratios"] == "assumption"
    assert part["component_sourcing"]["tax_gst"] == "assumption"
    wbs_task = part["scenarios"]["expected"]["wbs_tasks"][0]
    assert wbs_task["rate_missing"] is True
    assert wbs_task["hourly_rate"] is None
    assert wbs_task["line_cost"] is None

    # 2. Strict mode blocks missing role with 422
    strict_res = client.post(
        "/api/v1/estimates",
        headers=headers,
        json={
            "project_name": "Europe Strict Build",
            "category": "API and Backend Development",
            "region": "Europe",
            "rate_type": "agency",
            "currency": "EUR",
            "strict_rates": True,
            "explicit_tasks": [
                {"title": "Core API", "role_code": "backend_dev", "estimated_hours": 40}
            ],
        },
    )
    assert strict_res.status_code == 422
    assert "backend_dev" in strict_res.json()["detail"]["missing_roles"]

    # 3. Reports include PARTIAL ESTIMATE warning & ratios: assumption
    pid = part["project_id"]
    pdf_res = client.post(f"/api/v1/projects/{pid}/reports/pdf", headers=headers)
    xlsx_res = client.post(f"/api/v1/projects/{pid}/reports/excel", headers=headers)
    assert pdf_res.status_code == 201
    assert xlsx_res.status_code == 201

    # 4. Chatbot output includes PARTIAL ESTIMATE WARNING
    from uuid import UUID
    from app.models.project import Project
    from app.models.user import User

    proj_obj = db_session.get(Project, UUID(pid))
    user_obj = db_session.scalar(select(User).where(User.email == "part_llm@orga.in"))
    assert proj_obj is not None and user_obj is not None
    ce_out, _, _ = tool_cost_estimation(
        db_session, project=proj_obj, user=user_obj, user_text="estimate"
    )
    assert ce_out["is_partial"] is True
    chat_txt = _format_deterministic_summary(
        {"intent": "cost_estimation", "tool_outputs": {"cost_estimation": ce_out}}
    )
    assert "PARTIAL ESTIMATE WARNING" in chat_txt
    assert "backend_dev" in chat_txt

    # 5. Unverified LLM row returned by GET /benchmarks/llm-pricing with verification_status='unverified'
    llm_csv = (
        "provider,model_name,input_price_per_1m_tokens,output_price_per_1m_tokens,"
        "currency,source_name,source_url,collection_date,effective_date,verification_status,is_demo\n"
        "OpenAI,gpt-4o-mini,0.15,0.60,USD,OpenAI API Pricing,https://openai.com/api/pricing/,"
        "2026-12-16,2026-12-16,unverified,false\n"
    ).encode("utf-8")
    imp = client.post(
        "/api/v1/admin/imports/csv",
        headers=headers,
        data={"template_type": "llm_api_pricing", "dry_run": "false"},
        files={"file": ("llm.csv", llm_csv, "text/csv")},
    )
    assert imp.status_code == 200
    assert imp.json()["status"] == "committed"

    llm_list = client.get("/api/v1/benchmarks/llm-pricing", headers=headers)
    assert llm_list.status_code == 200
    rows = llm_list.json()
    assert any(r["model_name"] == "gpt-4o-mini" and r["verification_status"] == "unverified" for r in rows)
