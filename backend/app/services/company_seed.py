from datetime import date
from decimal import Decimal
from typing import List, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import (
    Company,
    CompanyLocation,
    CompanyPortfolio,
    CompanyReview,
    CompanyService,
)
from app.models.costing import EstimationConfig

COMPANY_WEIGHTS_SEED: List[Tuple[str, Decimal, str, str, str]] = [
    (
        "company_weight_specialization",
        Decimal("0.3000"),
        "weight",
        "company_scoring",
        "30% weight on technical stack & service specialization alignment.",
    ),
    (
        "company_weight_portfolio",
        Decimal("0.2000"),
        "weight",
        "company_scoring",
        "20% weight on sourced public portfolio and case studies.",
    ),
    (
        "company_weight_certifications",
        Decimal("0.1500"),
        "weight",
        "company_scoring",
        "15% weight on publicly verifiable security/cloud certifications.",
    ),
    (
        "company_weight_reviews",
        Decimal("0.1500"),
        "weight",
        "company_scoring",
        "15% weight on third-party reviews with platform, date, and count.",
    ),
    (
        "company_weight_location",
        Decimal("0.1000"),
        "weight",
        "company_scoring",
        "10% weight on geographic/city alignment.",
    ),
    (
        "company_weight_coverage",
        Decimal("0.1000"),
        "weight",
        "company_scoring",
        "10% weight on public profile data completeness.",
    ),
]


def ensure_phase5_seed_data(db: Session) -> None:
    """Idempotently seed company scoring weights and strictly 3 DEMO COMPANY rows."""
    for key, val, unit, cat, just in COMPANY_WEIGHTS_SEED:
        if db.scalar(select(EstimationConfig).where(EstimationConfig.config_key == key)) is None:
            db.add(
                EstimationConfig(
                    config_key=key,
                    value=val,
                    unit=unit,
                    category=cat,
                    justification=just,
                    is_active=True,
                )
            )
    db.flush()

    if db.scalar(select(Company.id).limit(1)) is not None:
        db.commit()
        return

    demo_date = date(2026, 12, 15)
    demo_url = "https://demo.costintel.local/placeholder"

    c1 = Company(
        name="DEMO COMPANY - Bengaluru AI Labs",
        slug="demo-company-bengaluru-ai-labs",
        official_website=demo_url,
        headquarters="Bengaluru, India",
        country="India",
        city="Bengaluru",
        company_category="AI/ML Companies",
        industry_focus=["SaaS", "FinTech", "Enterprise Automation"],
        technology_specialization=["Python", "FastAPI", "LangGraph", "PostgreSQL", "Next.js"],
        public_team_size="25-50 (DEMO)",
        years_experience=5,
        delivery_model="Dedicated Squad / Fixed Scope",
        support_model="Business Hours + SLA",
        public_pricing_min=Decimal("1500000"),
        public_pricing_max=Decimal("4500000"),
        public_pricing_currency="INR",
        public_pricing_note="DEMO placeholder range only",
        source_urls=[demo_url],
        field_provenance={
            "name": {"status": "estimated", "source_url": demo_url, "retrieved_at": str(demo_date)},
            "pricing": {"status": "estimated", "source_url": demo_url, "retrieved_at": str(demo_date)},
        },
        verification_status="estimated",
        last_verified_at=None,
        is_demo=True,
    )
    c2 = Company(
        name="DEMO COMPANY - Pune Cloud & SaaS Studio",
        slug="demo-company-pune-cloud-saas",
        official_website=demo_url,
        headquarters="Pune, India",
        country="India",
        city="Pune",
        company_category="Software Development Companies",
        industry_focus=["E-commerce", "HealthTech"],
        technology_specialization=["TypeScript", "Next.js", "PostgreSQL", "AWS", "Docker"],
        public_team_size="50-100 (DEMO)",
        years_experience=7,
        delivery_model="Agile Time & Material",
        support_model="24/7 Cloud Ops",
        source_urls=[demo_url],
        field_provenance={
            "name": {"status": "self_reported", "source_url": demo_url, "retrieved_at": str(demo_date)}
        },
        verification_status="self_reported",
        last_verified_at=None,
        is_demo=True,
    )
    c3 = Company(
        name="DEMO COMPANY - Global Data & Automation",
        slug="demo-company-global-data-automation",
        official_website=demo_url,
        headquarters="Austin, United States",
        country="United States",
        city="Austin",
        company_category="Data Engineering Companies",
        industry_focus=["Logistics", "Retail"],
        technology_specialization=["Python", "Spark", "Snowflake", "Airflow", "dbt"],
        public_team_size="100-250 (DEMO)",
        years_experience=9,
        delivery_model="Enterprise Retainer",
        support_model="Enterprise 24/7",
        source_urls=[demo_url],
        field_provenance={
            "name": {"status": "estimated", "source_url": demo_url, "retrieved_at": str(demo_date)}
        },
        verification_status="estimated",
        last_verified_at=None,
        is_demo=True,
    )
    db.add_all([c1, c2, c3])
    db.flush()

    db.add_all(
        [
            CompanyService(
                company_id=c1.id,
                service_name="RAG & AI Agent Development",
                category="AI & Automation",
                description="DEMO placeholder service",
                provenance_status="estimated",
                source_url=demo_url,
                retrieved_at=demo_date,
            ),
            CompanyService(
                company_id=c2.id,
                service_name="Multi-Tenant SaaS Engineering",
                category="Software & IT",
                description="DEMO placeholder service",
                provenance_status="self_reported",
                source_url=demo_url,
                retrieved_at=demo_date,
            ),
            CompanyService(
                company_id=c3.id,
                service_name="Enterprise Data Warehousing",
                category="Data Engineering & Analytics",
                description="DEMO placeholder service",
                provenance_status="estimated",
                source_url=demo_url,
                retrieved_at=demo_date,
            ),
            CompanyLocation(
                company_id=c1.id,
                country="India",
                city="Bengaluru",
                is_headquarters=True,
                provenance_status="estimated",
                source_url=demo_url,
                retrieved_at=demo_date,
            ),
            CompanyPortfolio(
                company_id=c1.id,
                title="DEMO Case Study - Support Ticket RAG",
                item_type="case_study",
                industry="SaaS",
                technologies=["Python", "LangGraph", "PostgreSQL"],
                summary="DEMO placeholder case study",
                source_url=demo_url,
                retrieved_at=demo_date,
                provenance_status="estimated",
            ),
            CompanyReview(
                company_id=c1.id,
                platform="DEMO Directory",
                rating=Decimal("4.60"),
                review_count=5,
                review_date=demo_date,
                source_url=demo_url,
                retrieved_at=demo_date,
                credibility_note="DEMO placeholder review — not a real rating",
                provenance_status="estimated",
            ),
        ]
    )
    db.commit()
