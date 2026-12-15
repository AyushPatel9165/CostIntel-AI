from datetime import datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.costing.seed import ensure_phase2_seed_data
from app.models.pricing_data import ExchangeRate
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


def _create_project_and_estimate(client: TestClient, headers: dict) -> tuple[str, str]:
    est = client.post(
        "/api/v1/estimates",
        headers=headers,
        json={
            "project_name": "Quotation Test Project",
            "category": "API and Backend Development",
            "region": "India",
            "city": "Bengaluru",
            "rate_type": "agency",
            "currency": "INR",
            "explicit_tasks": [
                {"title": "Core API", "role_code": "backend_dev", "estimated_hours": 100}
            ],
        },
    ).json()
    return est["project_id"], est["id"]


def test_file_validation_security_guards(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register(client, "sec_q@orga.in", "Sec Quote Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}
    pid, _ = _create_project_and_estimate(client, headers)

    # 1. Fake .pdf extension with plain text bytes
    r1 = client.post(
        f"/api/v1/projects/{pid}/quotations/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"not a real pdf", "application/pdf")},
    )
    assert r1.status_code == 422

    # 2. Wrong magic bytes for .png
    r2 = client.post(
        f"/api/v1/projects/{pid}/quotations/upload",
        headers=headers,
        files={"file": ("img.png", b"NOTPNGDATA", "image/png")},
    )
    assert r2.status_code == 422

    # 3. Path traversal filename
    r3 = client.post(
        f"/api/v1/projects/{pid}/quotations/upload",
        headers=headers,
        files={"file": ("../../etc/passwd.csv", b"a,b\n1,2\n", "text/csv")},
    )
    assert r3.status_code == 422

    # 4. Oversize > 10 MB
    big_bytes = b"a,b\n" + (b"1,2\n" * 3_000_000)
    r4 = client.post(
        f"/api/v1/projects/{pid}/quotations/upload",
        headers=headers,
        files={"file": ("big.csv", big_bytes, "text/csv")},
    )
    assert r4.status_code == 422

    # 5. Fake .docx (not a valid zip)
    r5 = client.post(
        f"/api/v1/projects/{pid}/quotations/upload",
        headers=headers,
        files={"file": ("bad.docx", b"plain text", "application/octet-stream")},
    )
    assert r5.status_code == 422


def test_org_isolation_and_consent_gate_and_not_found(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    org_a = _register(client, "q_a@orga.in", "Quote Org A")
    org_b = _register(client, "q_b@orgb.in", "Quote Org B")
    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}
    pid, _ = _create_project_and_estimate(client, headers_a)

    sparse_csv = b"item,notes\nCustom Portal,TBD\n"
    up = client.post(
        f"/api/v1/projects/{pid}/quotations/upload",
        headers=headers_a,
        data={"use_llm": "true", "llm_consent": "false"},
        files={"file": ("sparse.csv", sparse_csv, "text/csv")},
    )
    assert up.status_code == 201
    q = up.json()
    # Consent gate: llm_consent=false forces rules_only
    assert q["extraction_provider"] == "rules_only"
    assert q["llm_consent_given"] is False
    # Unextracted fields stay 'not found' / null
    assert q["vendor_name"] == "not found"
    assert q["quoted_amount"] is None

    doc_id = q["document_id"]
    qid = q["id"]

    # Org A can download; Org B gets 404 on download, quotation, and risks
    assert client.get(f"/api/v1/documents/{doc_id}/download", headers=headers_a).status_code == 200
    assert client.get(f"/api/v1/documents/{doc_id}/download", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/quotations/{qid}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/projects/{pid}/risks", headers=headers_b).status_code == 404


def test_all_finding_types_neutral_language_and_currency_refusal(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register(client, "cmp_q@orga.in", "Compare Quote Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}
    pid, est_id = _create_project_and_estimate(client, headers)

    # 1. Currency mismatch refusal (USD quote vs INR estimate with no FX rate)
    usd_q = client.post(
        f"/api/v1/projects/{pid}/quotations/manual",
        headers=headers,
        json={
            "vendor_name": "US Vendor",
            "quoted_amount": 10000,
            "currency": "USD",
            "scope_summary": "Backend API",
        },
    ).json()
    refuse = client.post(
        f"/api/v1/quotations/{usd_q['id']}/compare",
        headers=headers,
        json={"estimate_id": est_id},
    )
    assert refuse.status_code == 422
    assert "exchange_rates" in refuse.json()["detail"]

    # Add timestamped FX rate -> comparison now succeeds
    db_session.add(
        ExchangeRate(
            base_currency="USD",
            target_currency="INR",
            rate=Decimal("84.00"),
            rate_timestamp=datetime.now(timezone.utc),
            source_name="RBI Test",
            is_demo=False,
        )
    )
    db_session.commit()
    ok_fx = client.post(
        f"/api/v1/quotations/{usd_q['id']}/compare",
        headers=headers,
        json={"estimate_id": est_id},
    )
    assert ok_fx.status_code == 200
    assert ok_fx.json()["comparison_summary"]["fx_conversion"]["rate"] == 84.0

    # 2. High-priced quote with missing deliverables, duplicate line items, recurring, short timeline
    q_high = client.post(
        f"/api/v1/projects/{pid}/quotations/manual",
        headers=headers,
        json={
            "vendor_name": "High Price Vendor",
            "quoted_amount": 900000,
            "currency": "INR",
            "scope_summary": "not found",
            "modules": [],
            "timeline_weeks": 0.5,
            "recurring_charges": 25000,
            "line_items": [
                {"title": "Backend Setup", "category": "dev", "amount": 450000, "currency": "INR", "is_recurring": False},
                {"title": "Backend Setup", "category": "dev", "amount": 450000, "currency": "INR", "is_recurring": False},
            ],
        },
    ).json()
    cmp_high = client.post(
        f"/api/v1/quotations/{q_high['id']}/compare",
        headers=headers,
        json={"estimate_id": est_id},
    )
    assert cmp_high.status_code == 200
    findings = cmp_high.json()["findings"]
    ftypes = {f["finding_type"] for f in findings}
    assert "potential_overpricing" in ftypes
    assert "unclear_scope" in ftypes
    assert "missing_testing" in ftypes
    assert "missing_security" in ftypes
    assert "missing_documentation" in ftypes
    assert "missing_deployment" in ftypes
    assert "maintenance_gap" in ftypes
    assert "hidden_recurring_charges" in ftypes
    assert "duplicate_charges" in ftypes

    # Neutral language check: never accuse of fraud/scam
    banned = ("fraud", "scam", "cheat", "criminal")
    for f in findings:
        blob = f"{f['title']} {f['explanation']} {f['suggested_question']}".lower()
        assert not any(w in blob for w in banned)

    # 3. Low quote + 3-quote statistical outlier
    q_low = client.post(
        f"/api/v1/projects/{pid}/quotations/manual",
        headers=headers,
        json={
            "vendor_name": "Low Price Vendor",
            "quoted_amount": 50000,
            "currency": "INR",
            "scope_summary": "Testing, security, documentation, deployment included.",
            "modules": ["Core"],
        },
    ).json()
    q_mid = client.post(
        f"/api/v1/projects/{pid}/quotations/manual",
        headers=headers,
        json={
            "vendor_name": "Mid Vendor",
            "quoted_amount": 450000,
            "currency": "INR",
            "scope_summary": "Testing, security, documentation, deployment included.",
            "modules": ["Core"],
        },
    ).json()
    cmp_low = client.post(
        f"/api/v1/quotations/{q_low['id']}/compare",
        headers=headers,
        json={"estimate_id": est_id},
    )
    assert cmp_low.status_code == 200
    low_types = {f["finding_type"] for f in cmp_low.json()["findings"]}
    assert "unusually_low_quote" in low_types
    assert q_mid["id"]


def test_real_pdf_docx_xlsx_csv_image_upload_and_cross_org_access(
    client: TestClient, db_session: Session
) -> None:
    import io
    import docx
    import openpyxl
    from PIL import Image, ImageDraw
    from reportlab.pdfgen import canvas

    ensure_phase2_seed_data(db_session)
    org_a = _register(client, "real5_a@orga.in", "Real5 Org A")
    org_b = _register(client, "real5_b@orgb.in", "Real5 Org B")
    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}
    pid, _ = _create_project_and_estimate(client, headers_a)

    # 1. Real PDF
    pdf_buf = io.BytesIO()
    c = canvas.Canvas(pdf_buf)
    c.drawString(72, 720, "Vendor: Acme Tech Pvt Ltd")
    c.drawString(72, 700, "Total Quoted Amount: INR 450000")
    c.drawString(72, 680, "Timeline: 10 weeks")
    c.save()

    # 2. Real DOCX
    docx_buf = io.BytesIO()
    doc = docx.Document()
    doc.add_paragraph("Vendor: Beta Systems")
    doc.add_paragraph("Total: INR 520000")
    doc.add_paragraph("Timeline: 12 weeks")
    doc.save(docx_buf)

    # 3. Real XLSX
    xlsx_buf = io.BytesIO()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Vendor", "Amount", "Currency", "Timeline"])
    ws.append(["Gamma Cloud", 600000, "INR", "8 weeks"])
    wb.save(xlsx_buf)

    # 4. Real CSV
    csv_bytes = b"Vendor,Amount,Currency,Timeline\nDelta Labs,350000,INR,6 weeks\n"

    # 5. Real PNG image
    img_buf = io.BytesIO()
    img = Image.new("RGB", (400, 120), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((10, 20), "Quote INR 400000", fill="black")
    img.save(img_buf, format="PNG")

    uploads = [
        ("quote.pdf", pdf_buf.getvalue(), "application/pdf"),
        (
            "quote.docx",
            docx_buf.getvalue(),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        (
            "quote.xlsx",
            xlsx_buf.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ),
        ("quote.csv", csv_bytes, "text/csv"),
        ("quote.png", img_buf.getvalue(), "image/png"),
    ]

    for fname, raw, mime in uploads:
        res = client.post(
            f"/api/v1/projects/{pid}/quotations/upload",
            headers=headers_a,
            data={"use_llm": "false", "llm_consent": "false"},
            files={"file": (fname, raw, mime)},
        )
        assert res.status_code == 201, f"Failed uploading {fname}: {res.text}"
        body = res.json()
        assert body["document_id"]
        assert client.get(f"/api/v1/documents/{body['document_id']}/download", headers=headers_a).status_code == 200
        # Cross-org access denied (404)
        assert client.get(f"/api/v1/documents/{body['document_id']}/download", headers=headers_b).status_code == 404
        assert client.get(f"/api/v1/quotations/{body['id']}", headers=headers_b).status_code == 404
