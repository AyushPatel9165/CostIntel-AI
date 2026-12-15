from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.services.company_scoring import DEFAULT_WEIGHTS, compute_company_score
from app.services.company_seed import ensure_phase5_seed_data


def _register(client: TestClient, email: str, org_name: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Owner",
            "organization_name": org_name,
            "country": "India",
            "city": "Bengaluru",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_demo_seed_has_3_demo_companies_and_none_verified(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase5_seed_data(db_session)
    owner = _register(client, "comp1@orga.in", "Comp Org 1")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    res = client.get("/api/v1/companies", headers=headers)
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 3
    for c in items:
        assert c["is_demo"] is True
        assert c["name"].startswith("DEMO COMPANY")
        assert c["verification_status"] != "verified"


def test_missing_data_treated_as_unknown_with_no_penalty(db_session: Session) -> None:
    c_sparse = Company(
        name="Sparse Real Co",
        slug="sparse-real-co",
        country="India",
        city="Pune",
        company_category="Software Development Companies",
        technology_specialization=["Python", "PostgreSQL"],
        source_urls=["https://example.com/sparse"],
        verification_status="self_reported",
        is_demo=False,
    )
    db_session.add(c_sparse)
    db_session.commit()
    db_session.refresh(c_sparse)

    score = compute_company_score(
        c_sparse,
        weights=DEFAULT_WEIGHTS,
        target_technology="Python",
        target_country="India",
        target_city="Pune",
    )
    by_factor = {fc.factor: fc for fc in score.factor_contributions}
    assert by_factor["relevant_portfolio"].status == "unknown"
    assert by_factor["relevant_portfolio"].raw_score is None
    assert by_factor["review_credibility"].status == "unknown"
    assert by_factor["certifications"].status == "unknown"
    # Known factors are normalized instead of penalizing missing data to 0
    assert score.overall_score >= 70.0
    assert score.data_coverage_pct < 60.0


def test_company_comparison_and_discovery_filters(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase5_seed_data(db_session)
    owner = _register(client, "comp2@orga.in", "Comp Org 2")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    # Filter by country=India & technology=LangGraph
    filtered = client.get(
        "/api/v1/companies?country=India&technology=LangGraph", headers=headers
    ).json()
    assert filtered["total"] == 1
    assert "Bengaluru" in filtered["items"][0]["city"]

    # include_demo=false returns 0 before any real companies are imported
    no_demo = client.get("/api/v1/companies?include_demo=false", headers=headers).json()
    assert no_demo["total"] == 0

    all_ids = [c["id"] for c in client.get("/api/v1/companies", headers=headers).json()["items"]]
    cmp_res = client.post(
        "/api/v1/companies/compare",
        headers=headers,
        json={"company_ids": all_ids[:2], "target_technology": "Python"},
    )
    assert cmp_res.status_code == 200
    compared = cmp_res.json()
    assert len(compared) == 2
    assert len(compared[0]["factor_contributions"]) == 6


def test_company_csv_import_dry_run_commit_rollback_and_admin_only(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase5_seed_data(db_session)
    owner = _register(client, "comp3@orga.in", "Comp Org 3")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    # Member user gets 403 on admin company endpoints
    client.post(
        "/api/v1/organizations/users",
        headers=headers,
        json={
            "email": "member_c@orga.in",
            "password": "MemberPassword123!",
            "full_name": "Member",
            "role": "member",
        },
    )
    m_token = client.post(
        "/api/v1/auth/login",
        json={"email": "member_c@orga.in", "password": "MemberPassword123!"},
    ).json()["access_token"]
    m_headers = {"Authorization": f"Bearer {m_token}"}

    assert (
        client.post(
            "/api/v1/admin/companies",
            headers=m_headers,
            json={
                "name": "Blocked Co",
                "country": "India",
                "company_category": "IT Service Companies",
                "source_url": "https://example.com",
                "retrieved_at": str(date.today()),
            },
        ).status_code
        == 403
    )

    csv_bytes = (
        "name,official_website,country,city,company_category,industry_focus,"
        "technology_specialization,public_team_size,years_experience,delivery_model,"
        "support_model,source_url,retrieved_at,provenance_status,is_demo\n"
        "Verified Tech India,https://verifiedtech.in,India,Hyderabad,AI/ML Companies,"
        "FinTech;SaaS,Python;FastAPI,50-100,6,Dedicated Squad,24x7,"
        "https://verifiedtech.in/about,2026-12-15,verified,false\n"
    ).encode("utf-8")

    dry = client.post(
        "/api/v1/admin/companies/imports/csv",
        headers=headers,
        data={"template_type": "companies", "dry_run": "true"},
        files={"file": ("companies.csv", csv_bytes, "text/csv")},
    )
    assert dry.status_code == 200
    assert dry.json()["status"] == "dry_run"
    assert client.get("/api/v1/companies?include_demo=false", headers=headers).json()["total"] == 0

    commit = client.post(
        "/api/v1/admin/companies/imports/csv",
        headers=headers,
        data={"template_type": "companies", "dry_run": "false"},
        files={"file": ("companies.csv", csv_bytes, "text/csv")},
    )
    assert commit.status_code == 200
    batch_id = commit.json()["id"]
    assert client.get("/api/v1/companies?include_demo=false", headers=headers).json()["total"] == 1

    rb = client.post(f"/api/v1/admin/companies/imports/{batch_id}/rollback", headers=headers)
    assert rb.status_code == 200
    assert rb.json()["status"] == "rolled_back"
    assert client.get("/api/v1/companies?include_demo=false", headers=headers).json()["total"] == 0
