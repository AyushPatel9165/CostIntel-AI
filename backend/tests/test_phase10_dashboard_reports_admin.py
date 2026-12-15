from io import BytesIO
from pathlib import Path
from typing import Dict

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.database import get_db
from app.costing.seed import ensure_phase2_seed_data
from app.main import app
from app.models.audit_log import AuditLog
from app.models.base import Base
from app.models.user import UserRole
from tests.conftest import create_test_engine


def _build_client():
    engine = create_test_engine()
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        ensure_phase2_seed_data(db)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSessionLocal


def _register_org(client: TestClient, email: str, org_name: str) -> Dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": "Phase10 User",
            "organization_name": org_name,
            "country": "India",
            "city": "Bengaluru",
        },
    )
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_dashboard_empty_state_and_currency_isolated_db_match():
    client, _ = _build_client()
    try:
        headers_a = _register_org(client, "org_a@example.com", "Org Alpha")
        headers_b = _register_org(client, "org_b@example.com", "Org Beta")

        empty_res = client.get("/api/v1/dashboard/summary", headers=headers_a)
        assert empty_res.status_code == 200
        empty_data = empty_res.json()
        assert empty_data["is_empty"] is True
        assert empty_data["projects_analyzed"] == 0
        assert empty_data["currency_totals"] == []

        # Create 1 INR estimate and 1 USD estimate in Org A
        est_inr = client.post(
            "/api/v1/estimates",
            headers=headers_a,
            json={
                "project_name": "India SaaS Portal",
                "category": "SaaS Development",
                "region": "India",
                "city": "Bengaluru",
                "rate_type": "agency",
                "currency": "INR",
                "explicit_tasks": [
                    {
                        "title": "API Build",
                        "role_code": "backend_dev",
                        "estimated_hours": "100",
                        "complexity": "medium",
                    }
                ],
            },
        )
        assert est_inr.status_code == 201, est_inr.text
        inr_expected = float(est_inr.json()["scenarios"]["expected"]["total_project_cost"])

        est_usd = client.post(
            "/api/v1/estimates",
            headers=headers_a,
            json={
                "project_name": "US Analytics App",
                "category": "Analytics Platforms",
                "region": "United States",
                "city": "Other",
                "rate_type": "agency",
                "currency": "USD",
                "explicit_tasks": [
                    {
                        "title": "Pipeline Build",
                        "role_code": "backend_dev",
                        "estimated_hours": "50",
                        "complexity": "medium",
                    }
                ],
            },
        )
        assert est_usd.status_code == 201, est_usd.text
        usd_expected = float(est_usd.json()["scenarios"]["expected"]["total_project_cost"])

        # Create estimate in Org B (must never leak into Org A dashboard)
        est_b = client.post(
            "/api/v1/estimates",
            headers=headers_b,
            json={
                "project_name": "Org B Secret Project",
                "category": "Custom Software Development",
                "region": "India",
                "city": "Mumbai",
                "rate_type": "agency",
                "currency": "INR",
                "explicit_tasks": [
                    {
                        "title": "Secret Task",
                        "role_code": "backend_dev",
                        "estimated_hours": "80",
                        "complexity": "low",
                    }
                ],
            },
        )
        assert est_b.status_code == 201

        dash_res = client.get("/api/v1/dashboard/summary", headers=headers_a)
        assert dash_res.status_code == 200
        dash = dash_res.json()
        assert dash["is_empty"] is False
        assert dash["projects_analyzed"] == 2
        assert dash["estimates_count"] == 2
        assert dash["includes_demo_data"] is True

        curr_map = {c["currency"]: c for c in dash["currency_totals"]}
        assert set(curr_map.keys()) == {"INR", "USD"}
        assert round(float(curr_map["INR"]["total_expected_value"]), 2) == round(inr_expected, 2)
        assert round(float(curr_map["USD"]["total_expected_value"]), 2) == round(usd_expected, 2)
    finally:
        app.dependency_overrides.clear()


def test_reports_pdf_excel_contents_org_isolation_and_audit_log():
    client, SessionLocal = _build_client()
    try:
        headers_a = _register_org(client, "rep_a@example.com", "Report Org A")
        headers_b = _register_org(client, "rep_b@example.com", "Report Org B")

        est_res = client.post(
            "/api/v1/estimates",
            headers=headers_a,
            json={
                "project_name": "FinTech Compliance Engine",
                "category": "Custom Software Development",
                "region": "India",
                "city": "Bengaluru",
                "rate_type": "agency",
                "currency": "INR",
                "explicit_tasks": [
                    {
                        "title": "Core Ledger API",
                        "role_code": "backend_dev",
                        "estimated_hours": "120",
                        "complexity": "high",
                    }
                ],
            },
        )
        assert est_res.status_code == 201
        project_id = est_res.json()["project_id"]

        pdf_meta = client.post(f"/api/v1/projects/{project_id}/reports/pdf", headers=headers_a)
        assert pdf_meta.status_code == 201, pdf_meta.text
        pdf_id = pdf_meta.json()["id"]
        assert pdf_meta.json()["uses_demo_data"] is True
        assert pdf_meta.json()["confidence_level"] == "low"

        xlsx_meta = client.post(f"/api/v1/projects/{project_id}/reports/excel", headers=headers_a)
        assert xlsx_meta.status_code == 201, xlsx_meta.text
        xlsx_id = xlsx_meta.json()["id"]

        # Org B cannot list or download Org A reports
        assert client.get(f"/api/v1/projects/{project_id}/reports", headers=headers_b).status_code == 404
        assert client.get(f"/api/v1/reports/{pdf_id}/download", headers=headers_b).status_code == 404

        # Download PDF and inspect text
        pdf_dl = client.get(f"/api/v1/reports/{pdf_id}/download", headers=headers_a)
        assert pdf_dl.status_code == 200
        assert pdf_dl.headers["content-type"].startswith("application/pdf")
        reader = PdfReader(BytesIO(pdf_dl.content))
        pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "FinTech Compliance Engine" in pdf_text
        assert "DEMO DATA WARNING" in pdf_text
        assert "Assumptions" in pdf_text
        assert "Confidence Level" in pdf_text

        # Download Excel and inspect sheets
        xlsx_dl = client.get(f"/api/v1/reports/{xlsx_id}/download", headers=headers_a)
        assert xlsx_dl.status_code == 200
        wb = load_workbook(BytesIO(xlsx_dl.content))
        assert "Overview & Confidence" in wb.sheetnames
        assert "Cost Breakdown" in wb.sheetnames
        assert "Assumptions & Sources" in wb.sheetnames
        ov_vals = [row[1] for row in wb["Overview & Confidence"].iter_rows(values_only=True)]
        assert "FinTech Compliance Engine" in ov_vals
        assert "YES - DEMO WARNING" in ov_vals

        # Verify audit log recorded both downloads
        with SessionLocal() as db:
            dl_logs = db.scalars(
                select(AuditLog).where(AuditLog.action == "report.download")
            ).all()
            assert len(dl_logs) == 2
    finally:
        app.dependency_overrides.clear()


def test_admin_only_access_ml_status_and_user_settings_password_change():
    client, _ = _build_client()
    try:
        owner_headers = _register_org(client, "owner10@example.com", "Gov Org")

        # Create a regular member in same org
        create_member = client.post(
            "/api/v1/organizations/users",
            headers=owner_headers,
            json={
                "email": "member10@example.com",
                "password": "MemberPass123!",
                "full_name": "Regular Member",
                "role": UserRole.MEMBER.value,
            },
        )
        assert create_member.status_code == 201

        member_login = client.post(
            "/api/v1/auth/login",
            json={"email": "member10@example.com", "password": "MemberPass123!"},
        )
        member_headers = {"Authorization": f"Bearer {member_login.json()['access_token']}"}

        # Member blocked from admin endpoints
        assert client.get("/api/v1/admin/overview", headers=member_headers).status_code == 403
        assert client.get("/api/v1/organizations/users", headers=member_headers).status_code == 403
        assert client.get("/api/v1/audit-logs", headers=member_headers).status_code == 403

        # Owner accesses admin overview -> honest ML status
        ov_res = client.get("/api/v1/admin/overview", headers=owner_headers)
        assert ov_res.status_code == 200
        ov = ov_res.json()
        assert ov["ml_models_status"]["status"] == "not_trained"
        assert ov["ml_models_status"]["models"] == []
        assert len(ov["data_freshness"]) >= 1

        # User settings update
        patch_res = client.patch(
            "/api/v1/auth/me",
            headers=member_headers,
            json={
                "full_name": "Updated Member Name",
                "llm_consent_default": True,
                "default_region": "India",
                "default_city": "Pune",
                "default_rate_type": "freelancer",
            },
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["full_name"] == "Updated Member Name"
        assert patch_res.json()["default_city"] == "Pune"
        assert patch_res.json()["llm_consent_default"] is True

        # Wrong current password rejected
        bad_pw = client.post(
            "/api/v1/auth/change-password",
            headers=member_headers,
            json={"current_password": "WrongPassword!", "new_password": "NewMemberPass123!"},
        )
        assert bad_pw.status_code == 400

        # Valid password change succeeds and works for login
        good_pw = client.post(
            "/api/v1/auth/change-password",
            headers=member_headers,
            json={"current_password": "MemberPass123!", "new_password": "NewMemberPass123!"},
        )
        assert good_pw.status_code == 200

        relogin = client.post(
            "/api/v1/auth/login",
            json={"email": "member10@example.com", "password": "NewMemberPass123!"},
        )
        assert relogin.status_code == 200

        # Audit log filter checks password change
        aud = client.get(
            "/api/v1/audit-logs?action=auth.password_changed", headers=owner_headers
        )
        assert aud.status_code == 200
        assert len(aud.json()) >= 1
    finally:
        app.dependency_overrides.clear()
