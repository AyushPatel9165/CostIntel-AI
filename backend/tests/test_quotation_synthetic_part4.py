from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from app.models.costing import DeveloperRole, PricingSource, RateType, RegionalRate
from app.models.pricing_data import VendorQuoteRateStaging
from app.models.quotation import Quotation

FIXTURE_PDF = Path(__file__).resolve().parent / "fixtures" / "synthetic_test_quote.pdf"


def test_synthetic_quote_pdf_flags_neutral_language_and_never_enters_benchmarks(
    client, db_session
):
    assert FIXTURE_PDF.exists(), f"Missing fixture: {FIXTURE_PDF}"

    # Register user & org
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "part4_qa@example.com",
            "password": "StrongPassword123!",
            "full_name": "Part4 Tester",
            "organization_name": "Part4 Test Org",
            "country": "India",
            "city": "Bengaluru",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Ensure deterministic agency rates exist so minimum_cost >> INR 150,000
    src = PricingSource(
        name="Part4 Test Benchmark",
        source_url="https://example.com/part4-test",
        source_type="internal_test",
        region="India",
        currency="INR",
        verification_status="verified",
        collection_date=date(2026, 12, 16),
        is_demo=False,
    )
    db_session.add(src)
    db_session.flush()

    roles = db_session.scalars(select(DeveloperRole)).all()
    if not roles:
        for code, title in [
            ("backend_dev", "Backend Developer"),
            ("frontend_dev", "Frontend Developer"),
            ("ai_engineer", "AI Engineer"),
            ("qa_engineer", "QA Engineer"),
            ("ui_ux_designer", "UI/UX Designer"),
            ("devops_engineer", "DevOps Engineer"),
            ("solution_architect", "Solution Architect"),
            ("business_analyst", "Business Analyst"),
            ("security_engineer", "Security Engineer"),
            ("fullstack_dev", "Full-Stack Developer"),
        ]:
            r = DeveloperRole(code=code, name=title, category="engineering")
            db_session.add(r)
            roles.append(r)
        db_session.flush()

    for r in roles:
        db_session.add(
            RegionalRate(
                role_id=r.id,
                source_id=src.id,
                region="India",
                city="Bengaluru",
                rate_type=RateType.AGENCY,
                currency="INR",
                hourly_rate=Decimal("2500.00"),
                collection_date=date(2026, 12, 16),
                effective_date=date(2026, 12, 16),
                verification_status="verified",
                is_demo=False,
            )
        )
    db_session.commit()

    # Create independent estimate
    est_res = client.post(
        "/api/v1/estimates",
        headers=headers,
        json={
            "project_name": "Part4 Support Platform",
            "category": "AI & Automation",
            "region": "India",
            "city": "Bengaluru",
            "rate_type": "agency",
            "currency": "INR",
            "modules": ["Web Portal", "AI Chatbot", "Admin Dashboard"],
        },
    )
    assert est_res.status_code == 201
    est_data = est_res.json()
    project_id = est_data["project_id"]
    estimate_id = est_data["id"]

    # Upload synthetic PDF fixture without LLM consent
    with FIXTURE_PDF.open("rb") as f:
        up_res = client.post(
            f"/api/v1/projects/{project_id}/quotations/upload",
            headers=headers,
            files={"file": ("synthetic_test_quote.pdf", f, "application/pdf")},
            data={"llm_consent": "false"},
        )
    assert up_res.status_code == 201, up_res.text
    q_data = up_res.json()
    quotation_id = q_data["id"]
    assert Decimal(str(q_data["quoted_amount"])) == Decimal("150000")
    assert Decimal(str(q_data["recurring_charges"])) == Decimal("35000")

    # Compare quotation against independent estimate
    cmp_res = client.post(
        f"/api/v1/quotations/{quotation_id}/compare",
        headers=headers,
        json={"estimate_id": estimate_id},
    )
    assert cmp_res.status_code == 200, cmp_res.text
    analysis = cmp_res.json()
    findings = analysis["findings"]
    finding_types = {f["finding_type"] for f in findings}

    assert "unusually_low_quote" in finding_types
    assert "missing_testing" in finding_types
    assert "hidden_recurring_charges" in finding_types

    # Neutral language check: no fraud/scam accusations anywhere
    banned_words = ("fraud", "scam", "cheat", "cheating", "fake")
    for f in findings:
        combined = f"{f['title']} {f['explanation']} {f['suggested_question']}".lower()
        for word in banned_words:
            assert word not in combined, f"Non-neutral word '{word}' found in finding: {combined}"

    # Verify synthetic quote NEVER enters vendor_quote_rates staging or benchmarks
    staged_rows = db_session.scalars(select(VendorQuoteRateStaging)).all()
    assert len(staged_rows) == 0

    all_sources = db_session.scalars(select(PricingSource)).all()
    for s in all_sources:
        assert "SYNTHETIC" not in (s.name or "").upper()
        assert "SYNTHETIC" not in (s.notes or "").upper()

    bench_res = client.get("/api/v1/benchmarks/rates", headers=headers)
    assert bench_res.status_code == 200
    assert "SYNTHETIC TEST QUOTE" not in bench_res.text
