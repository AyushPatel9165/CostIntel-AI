"""Phase 4 India-First & Global Pricing validation & provenance tests."""

from __future__ import annotations

import csv
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.costing import DeveloperRole
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.services.csv_import import process_csv_import


def _seed_org_user_and_role(db_session: Session) -> tuple[Organization, User]:
    org = Organization(name="Phase4 India Org", slug=f"p4-org-{uuid.uuid4().hex[:6]}")
    db_session.add(org)
    db_session.flush()
    user = User(
        email=f"p4-admin-{uuid.uuid4().hex[:6]}@example.com",
        hashed_password="hashed",
        full_name="Phase4 Admin",
        role=UserRole.ADMIN,
        organization_id=org.id,
        is_active=True,
    )
    db_session.add(user)
    if not db_session.query(DeveloperRole).filter_by(code="backend_dev").first():
        db_session.add(
            DeveloperRole(
                code="backend_dev",
                name="Backend Developer",
                description="Backend engineer",
            )
        )
    db_session.commit()
    return org, user


def test_india_pricing_template_exists_with_required_columns() -> None:
    template_path = Path(__file__).resolve().parent.parent / "data" / "templates" / "india_pricing_rates.csv"
    assert template_path.exists()
    with template_path.open("r", encoding="utf-8") as fh:
        headers = next(csv.reader(fh))
    for col in (
        "role_code",
        "region",
        "city",
        "rate_type",
        "unit",
        "currency",
        "hourly_rate",
        "source_name",
        "source_url",
        "collection_date",
        "effective_date",
        "verification_status",
        "is_demo",
    ):
        assert col in headers


def test_reject_row_missing_source_url(db_session: Session) -> None:
    org, user = _seed_org_user_and_role(db_session)
    csv_text = (
        "role_code,region,city,rate_type,unit,currency,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "backend_dev,India,Bengaluru,agency,hourly,INR,2500,Vendor Quote,,2026-12-16,2026-12-16,self_reported,false\n"
    )
    batch = process_csv_import(
        db_session,
        template_type="agency_rates",
        filename="missing_url.csv",
        raw_bytes=csv_text.encode("utf-8"),
        organization_id=org.id,
        user_id=user.id,
        dry_run=True,
    )
    assert batch.invalid_rows >= 1
    assert any(err["field"] == "source_url" for err in batch.row_errors)


def test_reject_row_missing_collection_date(db_session: Session) -> None:
    org, user = _seed_org_user_and_role(db_session)
    csv_text = (
        "role_code,region,city,rate_type,unit,currency,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "backend_dev,India,Mumbai,freelancer,hourly,INR,1800,Public Rate,https://example.com/rates,,"
        "2026-12-16,self_reported,false\n"
    )
    batch = process_csv_import(
        db_session,
        template_type="freelancer_rates",
        filename="missing_date.csv",
        raw_bytes=csv_text.encode("utf-8"),
        organization_id=org.id,
        user_id=user.id,
        dry_run=True,
    )
    assert batch.invalid_rows >= 1
    assert any(err["field"] == "collection_date" for err in batch.row_errors)


def test_reject_row_missing_unit(db_session: Session) -> None:
    org, user = _seed_org_user_and_role(db_session)
    csv_text = (
        "role_code,region,city,rate_type,unit,currency,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "backend_dev,India,Pune,agency, ,INR,2200,Vendor Quote,https://example.com/rates,"
        "2026-12-16,2026-12-16,self_reported,false\n"
    )
    batch = process_csv_import(
        db_session,
        template_type="agency_rates",
        filename="missing_unit.csv",
        raw_bytes=csv_text.encode("utf-8"),
        organization_id=org.id,
        user_id=user.id,
        dry_run=True,
    )
    assert batch.invalid_rows >= 1
    assert any(err["field"] == "unit" for err in batch.row_errors)


def test_reject_non_demo_without_http_source_url(db_session: Session) -> None:
    org, user = _seed_org_user_and_role(db_session)
    csv_text = (
        "role_code,region,city,rate_type,unit,currency,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,is_demo\n"
        "backend_dev,India,Bengaluru,agency,hourly,INR,2500,Internal Sheet,local-file-only,"
        "2026-12-16,2026-12-16,self_reported,false\n"
    )
    batch = process_csv_import(
        db_session,
        template_type="agency_rates",
        filename="non_http_source.csv",
        raw_bytes=csv_text.encode("utf-8"),
        organization_id=org.id,
        user_id=user.id,
        dry_run=True,
    )
    assert batch.invalid_rows >= 1
    assert any("http://" in err["error"] or "source_url" in err["error"] for err in batch.row_errors)


def test_accept_valid_non_demo_india_agency_row(db_session: Session) -> None:
    org, user = _seed_org_user_and_role(db_session)
    csv_text = (
        "role_code,region,city,rate_type,unit,currency,hourly_rate,source_name,source_url,"
        "collection_date,effective_date,verification_status,license,is_demo\n"
        "backend_dev,India,Bengaluru,agency,hourly,INR,2500,Authorized Vendor Quote,"
        "https://example.com/quote-1,2026-12-16,2026-12-16,self_reported,Consented Benchmark,false\n"
    )
    batch = process_csv_import(
        db_session,
        template_type="agency_rates",
        filename="valid_india_agency.csv",
        raw_bytes=csv_text.encode("utf-8"),
        organization_id=org.id,
        user_id=user.id,
        dry_run=True,
    )
    assert batch.valid_rows == 1
    assert batch.invalid_rows == 0


def test_so_india_survey_uses_third_party_odbl_and_never_mixes_with_agency(
    db_session: Session,
) -> None:
    from datetime import date
    from decimal import Decimal
    from app.models.costing import PricingSource, RateType, RegionalRate
    from app.services.cost_estimation_service import load_rates_for_market

    so_csv = Path(__file__).resolve().parent.parent / "data" / "real_sources" / "so_2026_india_employee_salaries.csv"
    with so_csv.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 7
    assert all(r["verification_status"] == "third_party" for r in rows)
    assert all("ODbL" in r["license"] for r in rows)

    _seed_org_user_and_role(db_session)
    role = db_session.query(DeveloperRole).filter_by(code="backend_dev").one()
    src = PricingSource(
        name="Stack Overflow Developer Survey 2026",
        source_type="csv_import",
        source_url="https://github.com/StackExchange/Survey/raw/refs/heads/main/packages/archive/2026/survey_results_public.csv",
        license="Open Database License (ODbL v1.0) - Attribution: Stack Overflow",
        region="India",
        currency="INR",
        collection_date=date(2026, 12, 16),
        verification_status="third_party",
        is_demo=False,
    )
    db_session.add(src)
    db_session.flush()
    db_session.add(
        RegionalRate(
            role_id=role.id,
            source_id=src.id,
            region="India",
            city=None,
            rate_type=RateType.EMPLOYEE,
            currency="INR",
            unit="hourly",
            hourly_rate=Decimal("1200.00"),
            collection_date=date(2026, 12, 16),
            effective_date=date(2026, 12, 16),
            verification_status="third_party",
            is_demo=False,
        )
    )
    db_session.commit()

    agency_rates = load_rates_for_market(
        db_session, region="India", city="Bengaluru", rate_type="agency", currency="INR"
    )
    assert "backend_dev" not in agency_rates

    emp_rates = load_rates_for_market(
        db_session, region="India", city=None, rate_type="employee", currency="INR"
    )
    assert "backend_dev" in emp_rates
    assert emp_rates["backend_dev"].verification_status == "third_party"
