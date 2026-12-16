from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.costing.seed import ensure_phase2_seed_data
from app.models.costing import PricingSource, RegionalRate
from app.models.quotation import QuotationLineItem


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


def test_vendor_quote_requires_consent_and_3_distinct_vendors_and_anonymizes(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    org_a = _register(client, "vqr_a@orga.in", "VQR Org A")
    org_b = _register(client, "vqr_b@orgb.in", "VQR Org B")
    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    # 1. CSV without consent_flag=true must be rejected
    no_consent_csv = (
        "role_code,region,city,currency,hourly_rate,rate_type,unit,source_name,"
        "verification_status,collection_date,effective_date,quote_reference,consent_flag\n"
        "backend_dev,India,Bengaluru,INR,2100,agency,hourly,Authorized vendor quotation,"
        "self_reported,2026-12-16,2026-12-16,QUOTE-V1,false\n"
    ).encode("utf-8")
    r_no = client.post(
        "/api/v1/admin/vendor-quote-staging/import-csv",
        headers=headers_a,
        data={"dry_run": "false"},
        files={"file": ("no_consent.csv", no_consent_csv, "text/csv")},
    )
    assert r_no.status_code == 200
    assert r_no.json()["status"] == "failed"
    assert r_no.json()["invalid_rows"] == 1

    # 2. Import 2 distinct consented vendors -> approve -> must stay insufficient_data (no RegionalRate created)
    two_vendors_csv = (
        "role_code,region,city,currency,hourly_rate,rate_type,unit,source_name,"
        "verification_status,collection_date,effective_date,quote_reference,consent_flag\n"
        "backend_dev,India,Bengaluru,INR,2000,agency,hourly,Authorized vendor quotation,"
        "self_reported,2026-12-16,2026-12-16,SecretVendorAlpha-01,true\n"
        "backend_dev,India,Bengaluru,INR,2400,agency,hourly,Authorized vendor quotation,"
        "self_reported,2026-12-16,2026-12-16,SecretVendorBeta-02,true\n"
    ).encode("utf-8")
    dry = client.post(
        "/api/v1/admin/vendor-quote-staging/import-csv",
        headers=headers_a,
        data={"dry_run": "true"},
        files={"file": ("two.csv", two_vendors_csv, "text/csv")},
    )
    assert dry.status_code == 200
    assert dry.json()["status"] == "dry_run"
    assert dry.json()["valid_rows"] == 2

    imp2 = client.post(
        "/api/v1/admin/vendor-quote-staging/import-csv",
        headers=headers_a,
        data={"dry_run": "false"},
        files={"file": ("two.csv", two_vendors_csv, "text/csv")},
    )
    assert imp2.status_code == 200
    ids_2 = imp2.json()["staged_ids"]
    assert len(ids_2) == 2

    # Org B cannot see or review Org A's staging rows
    assert client.get("/api/v1/admin/vendor-quote-staging", headers=headers_b).json() == []
    assert (
        client.post(
            "/api/v1/admin/vendor-quote-staging/review",
            headers=headers_b,
            json={"staging_ids": ids_2, "action": "approve"},
        ).status_code
        == 404
    )

    rev2 = client.post(
        "/api/v1/admin/vendor-quote-staging/review",
        headers=headers_a,
        json={"staging_ids": ids_2, "action": "approve"},
    )
    assert rev2.status_code == 200
    assert rev2.json()["buckets"][0]["status"] == "insufficient_data"
    assert rev2.json()["buckets"][0]["sample_count"] == 2
    assert (
        db_session.scalar(
            select(PricingSource).where(PricingSource.name == "Authorized vendor quotation")
        )
        is None
    )

    # 3. Add 3rd distinct consented vendor -> approve -> publishes median=2400, min=2000, max=2600, sample_count=3
    third_csv = (
        "role_code,region,city,currency,hourly_rate,rate_type,unit,source_name,"
        "verification_status,collection_date,effective_date,quote_reference,consent_flag\n"
        "backend_dev,India,Bengaluru,INR,2600,agency,hourly,Authorized vendor quotation,"
        "self_reported,2026-12-16,2026-12-16,SecretVendorGamma-03,true\n"
    ).encode("utf-8")
    imp3 = client.post(
        "/api/v1/admin/vendor-quote-staging/import-csv",
        headers=headers_a,
        data={"dry_run": "false"},
        files={"file": ("three.csv", third_csv, "text/csv")},
    )
    ids_3 = imp3.json()["staged_ids"]
    rev3 = client.post(
        "/api/v1/admin/vendor-quote-staging/review",
        headers=headers_a,
        json={"staging_ids": ids_3, "action": "approve"},
    )
    assert rev3.status_code == 200
    bkt = rev3.json()["buckets"][0]
    assert bkt["status"] == "sourced"
    assert bkt["sample_count"] == 3
    assert bkt["median_rate"] == 2400.0
    assert bkt["min_rate"] == 2000.0
    assert bkt["max_rate"] == 2600.0

    # Verify benchmark endpoint exposes rate with zero vendor identity
    rates = client.get(
        "/api/v1/benchmarks/rates?region=India&city=Bengaluru&role_code=backend_dev&include_demo=false",
        headers=headers_a,
    ).json()
    assert len(rates) == 1
    assert float(rates[0]["hourly_rate"]) == 2400.0
    assert rates[0]["source_name"] == "Authorized vendor quotation"
    serialized = str(rates[0])
    assert "SecretVendorAlpha" not in serialized
    assert "SecretVendorBeta" not in serialized
    assert "SecretVendorGamma" not in serialized


def test_quotation_line_item_extraction_consent_and_org_isolation(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    org_a = _register(client, "vqe_a@orga.in", "VQE Org A")
    org_b = _register(client, "vqe_b@orgb.in", "VQE Org B")
    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    proj = client.post(
        "/api/v1/projects",
        headers=headers_a,
        json={"name": "Quote Extract Proj", "target_country": "India", "target_city": "Pune"},
    ).json()
    q = client.post(
        f"/api/v1/projects/{proj['id']}/quotations/manual",
        headers=headers_a,
        json={"vendor_name": "HiddenAgencyName", "quoted_amount": 400000, "currency": "INR"},
    ).json()

    from uuid import UUID

    db_session.add(
        QuotationLineItem(
            quotation_id=UUID(q["id"]),
            title="backend_dev API development",
            category="hourly_rate",
            amount=Decimal("2200"),
            currency="INR",
            notes="2200/hr for 100 hours",
        )
    )
    db_session.commit()

    # Without consent -> 422
    no_c = client.post(
        f"/api/v1/admin/vendor-quote-staging/extract/{q['id']}",
        headers=headers_a,
        json={"region": "India", "city": "Pune", "rate_type": "agency", "consent_flag": False},
    )
    assert no_c.status_code == 422

    # Org B -> 404
    assert (
        client.post(
            f"/api/v1/admin/vendor-quote-staging/extract/{q['id']}",
            headers=headers_b,
            json={"region": "India", "city": "Pune", "rate_type": "agency", "consent_flag": True},
        ).status_code
        == 404
    )

    # With consent -> staged with hashed fingerprint (no HiddenAgencyName)
    ok = client.post(
        f"/api/v1/admin/vendor-quote-staging/extract/{q['id']}",
        headers=headers_a,
        json={"region": "India", "city": "Pune", "rate_type": "agency", "consent_flag": True},
    )
    assert ok.status_code == 200
    assert ok.json()["staged_count"] == 1
    staged_list = client.get("/api/v1/admin/vendor-quote-staging", headers=headers_a).json()
    assert "HiddenAgencyName" not in str(staged_list)


def test_no_regional_rates_without_admin_approval_and_no_vendor_in_estimate_or_report(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    org_a = _register(client, "vqa_a@orga.in", "VQA Org A")
    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}

    # Create a member user in Org A (must be blocked from approving)
    client.post(
        "/api/v1/organizations/users",
        headers=headers_a,
        json={
            "email": "vqa_member@orga.in",
            "password": "MemberPassword123!",
            "full_name": "Member",
            "role": "member",
        },
    )
    mem_login = client.post(
        "/api/v1/auth/login",
        json={"email": "vqa_member@orga.in", "password": "MemberPassword123!"},
    )
    assert mem_login.status_code == 200
    headers_member = {"Authorization": f"Bearer {mem_login.json()['access_token']}"}

    # Stage 3 distinct vendors (still pending, NOT approved yet)
    three_csv = (
        "role_code,region,city,currency,hourly_rate,rate_type,unit,source_name,"
        "verification_status,collection_date,effective_date,quote_reference,consent_flag\n"
        "backend_dev,India,Mumbai,INR,2100,agency,hourly,Authorized vendor quotation,"
        "self_reported,2026-12-16,2026-12-16,PrivateVendorOne,true\n"
        "backend_dev,India,Mumbai,INR,2300,agency,hourly,Authorized vendor quotation,"
        "self_reported,2026-12-16,2026-12-16,PrivateVendorTwo,true\n"
        "backend_dev,India,Mumbai,INR,2500,agency,hourly,Authorized vendor quotation,"
        "self_reported,2026-12-16,2026-12-16,PrivateVendorThree,true\n"
    ).encode("utf-8")
    imp = client.post(
        "/api/v1/admin/vendor-quote-staging/import-csv",
        headers=headers_a,
        data={"dry_run": "false"},
        files={"file": ("three_mumbai.csv", three_csv, "text/csv")},
    ).json()
    ids = imp["staged_ids"]
    assert len(ids) == 3

    # (d) Before admin approval: zero non-demo regional_rates for Mumbai backend_dev
    before_rates = client.get(
        "/api/v1/benchmarks/rates?region=India&city=Mumbai&role_code=backend_dev&include_demo=false",
        headers=headers_a,
    ).json()
    assert before_rates == []

    # (d) Non-admin member cannot approve (403)
    assert (
        client.post(
            "/api/v1/admin/vendor-quote-staging/review",
            headers=headers_member,
            json={"staging_ids": ids, "action": "approve"},
        ).status_code
        == 403
    )

    # Admin approves -> now regional_rates has Mumbai backend_dev = 2300
    rev = client.post(
        "/api/v1/admin/vendor-quote-staging/review",
        headers=headers_a,
        json={"staging_ids": ids, "action": "approve"},
    )
    assert rev.status_code == 200
    assert rev.json()["buckets"][0]["status"] == "sourced"

    # (c) Vendor names never appear in benchmarks/sources, estimate API, or PDF report
    sources_blob = str(client.get("/api/v1/benchmarks/sources", headers=headers_a).json())
    est_res = client.post(
        "/api/v1/estimates",
        headers=headers_a,
        json={
            "project_name": "Mumbai Anonymized Estimate",
            "category": "API and Backend Development",
            "region": "India",
            "city": "Mumbai",
            "rate_type": "agency",
            "currency": "INR",
            "explicit_tasks": [
                {"title": "Core API", "role_code": "backend_dev", "estimated_hours": 40}
            ],
        },
    )
    assert est_res.status_code == 201
    est_blob = str(est_res.json())
    pid = est_res.json()["project_id"]
    pdf_rep = client.post(f"/api/v1/projects/{pid}/reports/pdf", headers=headers_a)
    assert pdf_rep.status_code == 201
    pdf_dl = client.get(f"/api/v1/reports/{pdf_rep.json()['id']}/download", headers=headers_a)
    assert pdf_dl.status_code == 200

    for secret_name in ("PrivateVendorOne", "PrivateVendorTwo", "PrivateVendorThree"):
        assert secret_name not in sources_blob
        assert secret_name not in est_blob
        assert secret_name.encode("utf-8") not in pdf_dl.content
