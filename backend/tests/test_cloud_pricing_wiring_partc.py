from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.costing.seed import ensure_phase2_seed_data
from app.models.pricing_data import CloudPricing, ExchangeRate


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


def test_cloud_pricing_wiring_sourced_vs_demo_fallback(
    client: TestClient, db_session: Session
) -> None:
    ensure_phase2_seed_data(db_session)
    owner = _register(client, "cloud_c@orga.in", "Cloud PartC Org")
    headers = {"Authorization": f"Bearer {owner['access_token']}"}

    # 1. Without any cloud_pricing rows -> infra & monthly stay DEMO
    est_demo = client.post(
        "/api/v1/estimates",
        headers=headers,
        json={
            "project_name": "No Cloud Rows",
            "category": "SaaS Development",
            "region": "India",
            "city": "Bengaluru",
            "rate_type": "agency",
            "currency": "INR",
            "explicit_tasks": [
                {"title": "Core API", "role_code": "backend_dev", "estimated_hours": 40}
            ],
        },
    )
    assert est_demo.status_code == 201
    b1 = est_demo.json()
    assert b1["component_sourcing"]["infra"] == "DEMO"
    assert b1["component_sourcing"]["monthly"] == "DEMO"
    assert b1["scenarios"]["expected"]["monthly_cloud"] == 12000.0

    # 2. Add ECB cross-rates (EUR->USD=1.00, EUR->INR=90.00 -> USD->INR=90.00) + CloudPricing rows
    now = datetime.now(timezone.utc)
    today = date.today()
    db_session.add_all(
        [
            ExchangeRate(
                base_currency="EUR",
                target_currency="USD",
                rate=Decimal("1.00"),
                rate_timestamp=now,
                source_name="ECB Test",
                is_demo=False,
            ),
            ExchangeRate(
                base_currency="EUR",
                target_currency="INR",
                rate=Decimal("90.00"),
                rate_timestamp=now,
                source_name="ECB Test",
                is_demo=False,
            ),
            CloudPricing(
                provider="Azure",
                service_name="Compute: Virtual Machines Standard_B2s (centralindia)",
                region="India",
                unit="1 Hour",
                price_per_unit=Decimal("0.05"),
                currency="USD",
                source_name="Azure Retail Prices API",
                source_url="https://prices.azure.com/api/retail/prices",
                collection_date=today,
                effective_date=today,
                verification_status="verified",
                is_demo=False,
            ),
            CloudPricing(
                provider="AWS",
                service_name="Storage: Amazon S3 Standard (ap-south-1)",
                region="India",
                unit="GB-Mo",
                price_per_unit=Decimal("0.02"),
                currency="USD",
                source_name="AWS Price List Bulk API",
                source_url="https://pricing.us-east-1.amazonaws.com",
                collection_date=today,
                effective_date=today,
                verification_status="verified",
                is_demo=False,
            ),
        ]
    )
    db_session.commit()

    # Expected monthly_cloud = (0.05 * 730 + 0.02 * 100) * 90 = (36.5 + 2.0) * 90 = 3465.00 INR
    est_sourced = client.post(
        "/api/v1/estimates",
        headers=headers,
        json={
            "project_name": "Sourced Cloud Rows",
            "category": "SaaS Development",
            "region": "India",
            "city": "Bengaluru",
            "rate_type": "agency",
            "currency": "INR",
            "explicit_tasks": [
                {"title": "Core API", "role_code": "backend_dev", "estimated_hours": 40}
            ],
        },
    )
    assert est_sourced.status_code == 201
    b2 = est_sourced.json()
    assert b2["component_sourcing"]["infra"] == "partially sourced"
    assert b2["component_sourcing"]["monthly"] == "partially sourced"
    assert b2["scenarios"]["expected"]["monthly_cloud"] == 3465.0
