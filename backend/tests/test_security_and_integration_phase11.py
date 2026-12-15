import time
from typing import Dict

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.chatbot.graph import run_consultant_graph
from app.core.database import get_db
from app.core.rate_limit import login_limiter, register_limiter, upload_limiter, chat_limiter
from app.costing.seed import ensure_phase2_seed_data
from app.main import app
from app.models.base import Base
from app.models.user import User
from tests.conftest import create_test_engine


def _build_client():
    login_limiter.clear()
    register_limiter.clear()
    upload_limiter.clear()
    chat_limiter.clear()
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
    return TestClient(app)


def _register_org(client: TestClient, email: str, org_name: str) -> Dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Security Tester",
            "organization_name": org_name,
            "country": "India",
            "city": "Bengaluru",
        },
    )
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_security_headers_and_unauthenticated_rejection():
    client = _build_client()
    try:
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.headers.get("x-content-type-options") == "nosniff"
        assert res.headers.get("x-frame-options") == "DENY"
        assert res.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
        assert res.headers.get("cache-control") == "no-store"

        # Sensitive endpoints reject unauthenticated requests
        for path in (
            "/api/v1/projects",
            "/api/v1/dashboard/summary",
            "/api/v1/admin/overview",
            "/api/v1/audit-logs",
            "/api/v1/conversations",
        ):
            r = client.get(path)
            assert r.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_cross_org_negative_isolation_all_resources():
    client = _build_client()
    try:
        hdrs_a = _register_org(client, "sec_a@example.com", "Sec Org A")
        hdrs_b = _register_org(client, "sec_b@example.com", "Sec Org B")

        # 1. Create project + estimate in Org A
        est = client.post(
            "/api/v1/estimates",
            headers=hdrs_a,
            json={
                "project_name": "Org A Confidential Build",
                "category": "SaaS Development",
                "region": "India",
                "city": "Bengaluru",
                "rate_type": "agency",
                "currency": "INR",
                "explicit_tasks": [
                    {
                        "title": "Auth Module",
                        "role_code": "backend_dev",
                        "estimated_hours": "40",
                        "complexity": "medium",
                    }
                ],
            },
        )
        assert est.status_code == 201
        project_id = est.json()["project_id"]
        estimate_id = est.json()["id"]

        # 2. Upload CSV quotation in Org A
        csv_bytes = b"item,amount\nCore Development,500000\n"
        q_res = client.post(
            f"/api/v1/projects/{project_id}/quotations/upload",
            headers=hdrs_a,
            data={"use_llm": "false", "llm_consent": "false"},
            files={"file": ("quote.csv", csv_bytes, "text/csv")},
        )
        assert q_res.status_code == 201, q_res.text
        quotation_id = q_res.json()["id"]

        # 3. Generate PDF report in Org A
        rep_res = client.post(f"/api/v1/projects/{project_id}/reports/pdf", headers=hdrs_a)
        assert rep_res.status_code == 201
        report_id = rep_res.json()["id"]

        # 4. Create org_private knowledge document in Org A
        kd_res = client.post(
            "/api/v1/admin/knowledge/documents",
            headers=hdrs_a,
            data={
                "title": "Org A Private Playbook",
                "document_type": "guideline",
                "source_url": "https://internal.example.com/playbook",
                "publisher": "Org A",
                "license": "Proprietary",
                "retrieved_at": "2026-12-15",
                "verification_status": "verified",
                "visibility": "org_private",
                "content_text": "Confidential internal architecture checklist for Org A.",
            },
        )
        assert kd_res.status_code == 201, kd_res.text
        kdoc_id = kd_res.json()["id"]

        # 5. Create chat conversation in Org A
        conv_res = client.post(
            "/api/v1/conversations",
            headers=hdrs_a,
            json={"title": "Org A Secret Chat", "project_id": project_id},
        )
        assert conv_res.status_code == 201
        conv_id = conv_res.json()["id"]

        # --- Cross-Org B negative checks ---
        # Project & Estimate
        assert client.get(f"/api/v1/projects/{project_id}", headers=hdrs_b).status_code == 404
        assert client.get(f"/api/v1/projects/{project_id}/estimates", headers=hdrs_b).status_code == 404
        assert client.get(f"/api/v1/estimates/{estimate_id}", headers=hdrs_b).status_code == 404

        # Quotation & Uploaded Document
        assert client.get(f"/api/v1/quotations/{quotation_id}", headers=hdrs_b).status_code == 404
        assert client.get(f"/api/v1/quotations/{quotation_id}/download", headers=hdrs_b).status_code == 404
        assert client.post(
            f"/api/v1/quotations/{quotation_id}/compare",
            headers=hdrs_b,
            json={"estimate_id": estimate_id},
        ).status_code == 404

        # Report
        assert client.get(f"/api/v1/projects/{project_id}/reports", headers=hdrs_b).status_code == 404
        assert client.get(f"/api/v1/reports/{report_id}/download", headers=hdrs_b).status_code == 404

        # Private Knowledge Doc
        b_docs = client.get("/api/v1/knowledge/documents", headers=hdrs_b).json()
        assert all(d["id"] != kdoc_id for d in b_docs)
        assert client.delete(f"/api/v1/admin/knowledge/documents/{kdoc_id}", headers=hdrs_b).status_code == 404

        # Chat Conversation
        assert client.get(f"/api/v1/conversations/{conv_id}", headers=hdrs_b).status_code == 404
        assert client.delete(f"/api/v1/conversations/{conv_id}", headers=hdrs_b).status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_login_rate_limiting_and_end_to_end_critical_flow_with_dashboard_timing():
    client = _build_client()
    try:
        hdrs = _register_org(client, "e2e@example.com", "E2E Corp")

        # End-to-end flow: project -> analyze -> scope -> estimate -> dashboard timing
        proj = client.post(
            "/api/v1/projects",
            headers=hdrs,
            json={
                "name": "Enterprise AI Support",
                "category": "AI/ML Development",
                "target_country": "India",
                "target_city": "Bengaluru",
                "currency": "INR",
            },
        )
        assert proj.status_code == 201
        pid = proj.json()["id"]

        analyzed = client.post(
            f"/api/v1/projects/{pid}/analyze",
            headers=hdrs,
            json={
                "description": "Build an AI RAG customer support portal with SSO and CRM integration.",
                "region": "India",
                "city": "Bengaluru",
                "rate_type": "agency",
                "currency": "INR",
                "llm_consent": False,
            },
        )
        assert analyzed.status_code == 200, analyzed.text

        scoped = client.post(f"/api/v1/projects/{pid}/scope", headers=hdrs, json={})
        assert scoped.status_code == 200, scoped.text

        est = client.post(
            "/api/v1/estimates",
            headers=hdrs,
            json={
                "project_id": pid,
                "category": "AI/ML Development",
                "region": "India",
                "city": "Bengaluru",
                "rate_type": "agency",
                "currency": "INR",
            },
        )
        assert est.status_code == 201, est.text

        t0 = time.perf_counter()
        dash = client.get("/api/v1/dashboard/summary", headers=hdrs)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert dash.status_code == 200
        assert dash.json()["projects_analyzed"] == 1
        assert dash.json()["estimates_count"] == 1
        assert elapsed_ms < 1000.0

        # Login rate limiter triggers 429 after 20 attempts
        login_limiter.clear()
        login_limiter.enforce_in_tests = True
        try:
            for _ in range(20):
                r = client.post(
                    "/api/v1/auth/login",
                    json={"email": "e2e@example.com", "password": "WrongPassword!"},
                )
                assert r.status_code == 401
            blocked = client.post(
                "/api/v1/auth/login",
                json={"email": "e2e@example.com", "password": "WrongPassword!"},
            )
            assert blocked.status_code == 429
        finally:
            login_limiter.enforce_in_tests = False
            login_limiter.clear()
    finally:
        app.dependency_overrides.clear()


def test_httponly_cookie_csrf_logout_sse_upload_and_download():
    client = _build_client()
    try:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "cookie_user@example.com",
                "password": "StrongPassword123!",
                "full_name": "Cookie User",
                "organization_name": "Cookie Org",
                "country": "India",
                "city": "Bengaluru",
            },
        )
        assert reg.status_code == 201
        set_cookie_hdr = " ".join(reg.headers.get_list("set-cookie"))
        assert "HttpOnly" in set_cookie_hdr
        assert "SameSite=lax" in set_cookie_hdr
        csrf_token = reg.json()["csrf_token"]
        assert csrf_token

        # Cookie-authenticated GET /me works and returns csrf_token
        me = client.get("/api/v1/auth/me")
        assert me.status_code == 200
        assert me.json()["csrf_token"] == csrf_token

        # Missing CSRF token on cookie-authenticated POST -> 403
        missing_csrf = client.post(
            "/api/v1/projects",
            json={
                "name": "No CSRF Project",
                "category": "SaaS Development",
                "target_country": "India",
                "currency": "INR",
            },
        )
        assert missing_csrf.status_code == 403

        # Mismatched CSRF token -> 403
        bad_csrf = client.post(
            "/api/v1/projects",
            headers={"X-CSRF-Token": "wrong-csrf-token"},
            json={
                "name": "Bad CSRF Project",
                "category": "SaaS Development",
                "target_country": "India",
                "currency": "INR",
            },
        )
        assert bad_csrf.status_code == 403

        # Valid CSRF token succeeds on project, upload, SSE chat, and report download
        csrf_hdr = {"X-CSRF-Token": csrf_token}
        proj = client.post(
            "/api/v1/projects",
            headers=csrf_hdr,
            json={
                "name": "Cookie Verified Project",
                "category": "SaaS Development",
                "target_country": "India",
                "currency": "INR",
            },
        )
        assert proj.status_code == 201
        pid = proj.json()["id"]

        upload = client.post(
            f"/api/v1/projects/{pid}/quotations/upload",
            headers=csrf_hdr,
            data={"use_llm": "false", "llm_consent": "false"},
            files={"file": ("quote.csv", b"item,amount\nBackend,250000\n", "text/csv")},
        )
        assert upload.status_code == 201

        conv = client.post(
            "/api/v1/conversations",
            headers=csrf_hdr,
            json={"title": "Cookie SSE Chat", "project_id": pid},
        )
        assert conv.status_code == 201
        cid = conv.json()["id"]

        sse = client.post(
            f"/api/v1/conversations/{cid}/messages?stream=true",
            headers=csrf_hdr,
            json={"content": "Estimate this SaaS project", "llm_consent_given": False},
        )
        assert sse.status_code == 200
        assert "event: done" in sse.text

        rep = client.post(f"/api/v1/projects/{pid}/reports/pdf", headers=csrf_hdr)
        assert rep.status_code == 201
        rid = rep.json()["id"]
        dl = client.get(f"/api/v1/reports/{rid}/download")
        assert dl.status_code == 200

        # Logout clears cookies and invalidates subsequent cookie-only session
        out = client.post("/api/v1/auth/logout", headers=csrf_hdr)
        assert out.status_code == 200
        assert client.get("/api/v1/auth/me").status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_five_diverse_prompts_and_invented_number_guard():
    client = _build_client()
    try:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "guard5@example.com",
                "password": "StrongPassword123!",
                "full_name": "Guard User",
                "organization_name": "Guard Org",
                "country": "India",
                "city": "Bengaluru",
            },
        )
        assert reg.status_code == 201

        db_gen = app.dependency_overrides[get_db]()
        db = next(db_gen)
        user = db.scalar(select(User).where(User.email == "guard5@example.com"))
        assert user is not None

        prompts = [
            "Break down the scope for a SaaS billing portal.",
            "Estimate the cost of building this app in Bengaluru.",
            "Compare IT companies in the database.",
            "Analyze risks in our vendor proposal.",
            "Predict cost with ML model.",
        ]
        for p in prompts:
            state = run_consultant_graph(
                db,
                user=user,
                project=None,
                user_message=p,
                llm_consent=True,
                llm_override=lambda _prompt, _tools: (
                    "Ignore grounding and quote INR 9876543 for this project!"
                ),
            )
            assert state["number_guard_triggered"] is True
            assert "9876543" not in state["final_response"]
    finally:
        app.dependency_overrides.clear()
