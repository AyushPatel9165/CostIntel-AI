from datetime import date
from decimal import Decimal
from typing import Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.costing.salary_converter import convert_salary_to_productive_hourly_rate
from app.models.costing import (
    DeveloperRole,
    EstimationConfig,
    PricingSource,
    RateType,
    RegionalRate,
)

DEMO_SOURCE_NAME = "DEMO - UNVERIFIED"

ROLES_SEED: List[Tuple[str, str, str]] = [
    ("business_analyst", "Business Analyst", "management"),
    ("pm", "Project Manager", "management"),
    ("solution_architect", "Solution Architect", "engineering"),
    ("ui_ux_designer", "UI/UX Designer", "design"),
    ("frontend_dev", "Frontend Developer", "engineering"),
    ("backend_dev", "Backend Developer", "engineering"),
    ("fullstack_dev", "Full-Stack Developer", "engineering"),
    ("data_engineer", "Data Engineer", "ai_data"),
    ("ml_engineer", "ML Engineer", "ai_data"),
    ("ai_engineer", "AI Engineer", "ai_data"),
    ("devops_engineer", "DevOps Engineer", "engineering"),
    ("qa_engineer", "QA Engineer", "quality_security"),
    ("security_engineer", "Security Engineer", "quality_security"),
]

CONFIG_SEED: List[Tuple[str, Decimal, str, str, str]] = [
    (
        "qa_ratio",
        Decimal("0.1500"),
        "ratio",
        "delivery",
        "UNCALIBRATED HEURISTIC: 15% of development cost allocated for functional, regression, and integration QA.",
    ),
    (
        "pm_ratio",
        Decimal("0.1200"),
        "ratio",
        "delivery",
        "UNCALIBRATED HEURISTIC: 12% of development cost allocated for sprint planning, tracking, and stakeholder management.",
    ),
    (
        "deployment_ratio",
        Decimal("0.0500"),
        "ratio",
        "delivery",
        "UNCALIBRATED HEURISTIC: 5% of development cost allocated for CI/CD release, cutover, and production verification.",
    ),
    (
        "annual_maintenance_ratio",
        Decimal("0.1800"),
        "ratio",
        "operations",
        "UNCALIBRATED HEURISTIC: 18% of initial development cost per year for dependency updates, bug fixes, and minor patches.",
    ),
    (
        "contingency_min",
        Decimal("0.0500"),
        "ratio",
        "risk",
        "UNCALIBRATED HEURISTIC: 5% contingency buffer for tightly scoped MVP builds with low requirement volatility.",
    ),
    (
        "contingency_expected",
        Decimal("0.1500"),
        "ratio",
        "risk",
        "UNCALIBRATED HEURISTIC: 15% standard contingency for typical scope clarifications and integration edge cases.",
    ),
    (
        "contingency_premium",
        Decimal("0.2500"),
        "ratio",
        "risk",
        "UNCALIBRATED HEURISTIC: 25% enterprise contingency for compliance, security hardening, and high-availability SLAs.",
    ),
    (
        "tax_rate_india_gst",
        Decimal("0.1800"),
        "ratio",
        "tax",
        "18% GST applicable to IT and software services billed in India.",
    ),
    (
        "tax_rate_default",
        Decimal("0.0000"),
        "ratio",
        "tax",
        "0% default tax when cross-border B2B reverse-charge or regional tax rate is unspecified.",
    ),
    (
        "scenario_min_hours_factor",
        Decimal("0.8000"),
        "ratio",
        "scenario",
        "UNCALIBRATED HEURISTIC: 0.80x baseline hours for lean MVP delivery excluding optional enhancements.",
    ),
    (
        "scenario_expected_hours_factor",
        Decimal("1.0000"),
        "ratio",
        "scenario",
        "UNCALIBRATED HEURISTIC: 1.00x baseline WBS hours for fair market delivery.",
    ),
    (
        "scenario_premium_hours_factor",
        Decimal("1.3000"),
        "ratio",
        "scenario",
        "UNCALIBRATED HEURISTIC: 1.30x baseline hours for enterprise resilience, auditability, and load testing.",
    ),
    (
        "salary_benefits_multiplier",
        Decimal("1.2000"),
        "ratio",
        "salary_conversion",
        "UNCALIBRATED HEURISTIC: 1.20x base salary to account for statutory benefits (PF, insurance, gratuity, leave).",
    ),
    (
        "salary_overhead_multiplier",
        Decimal("1.1500"),
        "ratio",
        "salary_conversion",
        "UNCALIBRATED HEURISTIC: 1.15x overhead multiplier for hardware, workspace, and IT tooling.",
    ),
    (
        "salary_utilization_rate",
        Decimal("0.7500"),
        "ratio",
        "salary_conversion",
        "UNCALIBRATED HEURISTIC: 75% productive project utilization (excluding holidays, meetings, and training).",
    ),
    (
        "salary_annual_working_hours",
        Decimal("1920.0000"),
        "hours",
        "salary_conversion",
        "UNCALIBRATED HEURISTIC: 1920 nominal working hours/year (240 working days x 8 hours/day).",
    ),
    (
        "timeline_productive_hours_per_week",
        Decimal("35.0000"),
        "hours/week",
        "timeline",
        "UNCALIBRATED HEURISTIC: 35 productive engineering hours per person per week (40h week minus ceremonies, code reviews, and context switching).",
    ),
    (
        "timeline_effective_team_size",
        Decimal("3.0000"),
        "persons",
        "timeline",
        "UNCALIBRATED HEURISTIC: Default effective parallel squad size cap of 3 engineers (bounded by active roles).",
    ),
    (
        "timeline_parallelism_efficiency",
        Decimal("0.8000"),
        "ratio",
        "timeline",
        "UNCALIBRATED HEURISTIC: 80% parallelization efficiency across multi-person squads to account for code reviews, integration sync, and handoffs.",
    ),
    (
        "timeline_min_weeks",
        Decimal("1.0000"),
        "weeks",
        "timeline",
        "UNCALIBRATED HEURISTIC: Minimum 1.0 week floor for environment setup, verification, and release overhead.",
    ),
    (
        "infra_setup_base_amount",
        Decimal("25000.0000"),
        "INR",
        "infrastructure",
        "Baseline one-time cloud VPC, managed DB, and CI/CD setup cost (DEMO placeholder).",
    ),
    (
        "software_licenses_base_amount",
        Decimal("15000.0000"),
        "INR",
        "software",
        "Baseline one-time development and security tooling licenses (DEMO placeholder).",
    ),
    (
        "third_party_per_integration_amount",
        Decimal("10000.0000"),
        "INR",
        "software",
        "Baseline setup & sandbox cost per external API integration (DEMO placeholder).",
    ),
    (
        "monthly_cloud_base_amount",
        Decimal("12000.0000"),
        "INR",
        "operations",
        "Baseline monthly compute, managed PostgreSQL, and storage cost (DEMO placeholder).",
    ),
    (
        "monthly_apis_base_amount",
        Decimal("6000.0000"),
        "INR",
        "operations",
        "Baseline monthly third-party/LLM API consumption estimate (DEMO placeholder).",
    ),
    (
        "monthly_subscriptions_base_amount",
        Decimal("4000.0000"),
        "INR",
        "operations",
        "Baseline monthly SaaS/auth/email service subscriptions (DEMO placeholder).",
    ),
    (
        "monthly_monitoring_base_amount",
        Decimal("3000.0000"),
        "INR",
        "operations",
        "Baseline monthly APM, log retention, and uptime alerting cost (DEMO placeholder).",
    ),
    (
        "monthly_support_base_amount",
        Decimal("10000.0000"),
        "INR",
        "operations",
        "Baseline monthly L1/L2 operational support retainer (DEMO placeholder).",
    ),
]

# Placeholder DEMO agency rates in INR/hr for Bengaluru; other cities/types scale deterministically.
DEMO_BASE_INR_AGENCY: Dict[str, Decimal] = {
    "business_analyst": Decimal("1800"),
    "pm": Decimal("2400"),
    "solution_architect": Decimal("3200"),
    "ui_ux_designer": Decimal("1900"),
    "frontend_dev": Decimal("2000"),
    "backend_dev": Decimal("2200"),
    "fullstack_dev": Decimal("2300"),
    "data_engineer": Decimal("2500"),
    "ml_engineer": Decimal("2800"),
    "ai_engineer": Decimal("3000"),
    "devops_engineer": Decimal("2400"),
    "qa_engineer": Decimal("1500"),
    "security_engineer": Decimal("2700"),
}

INDIA_CITY_FACTORS: List[Tuple[str, Decimal]] = [
    ("Bengaluru", Decimal("1.00")),
    ("Mumbai", Decimal("1.00")),
    ("Delhi NCR", Decimal("0.95")),
    ("Hyderabad", Decimal("0.92")),
    ("Pune", Decimal("0.90")),
    ("Chennai", Decimal("0.90")),
    ("Indore", Decimal("0.75")),
    ("Ahmedabad", Decimal("0.78")),
    ("Jaipur", Decimal("0.75")),
    ("Kolkata", Decimal("0.80")),
    ("Other cities", Decimal("0.75")),
]

RATE_TYPE_FACTORS: List[Tuple[RateType, Decimal]] = [
    (RateType.FREELANCER, Decimal("0.70")),
    (RateType.AGENCY, Decimal("1.00")),
    (RateType.CONSULTING, Decimal("1.35")),
    (RateType.ENTERPRISE, Decimal("1.70")),
]


def ensure_phase2_seed_data(db: Session) -> None:
    """Idempotently seed roles, config justifications, and DEMO - UNVERIFIED rates."""
    source = db.scalar(select(PricingSource).where(PricingSource.name == DEMO_SOURCE_NAME))
    if source is None:
        source = PricingSource(
            name=DEMO_SOURCE_NAME,
            source_type="demo_placeholder",
            source_url=None,
            license="Internal Demo Placeholder",
            region="Global",
            currency="INR",
            collection_date=date(2026, 12, 15),
            verification_status="demo",
            is_demo=True,
            notes=(
                "Placeholder development rates labeled DEMO - UNVERIFIED. "
                "Replace with verified market datasets in Phase 4."
            ),
        )
        db.add(source)
        db.flush()

    roles_by_code: Dict[str, DeveloperRole] = {}
    for code, name, category in ROLES_SEED:
        role = db.scalar(select(DeveloperRole).where(DeveloperRole.code == code))
        if role is None:
            role = DeveloperRole(code=code, name=name, category=category, is_active=True)
            db.add(role)
            db.flush()
        roles_by_code[code] = role

    for key, val, unit, category, justification in CONFIG_SEED:
        existing_cfg = db.scalar(
            select(EstimationConfig).where(EstimationConfig.config_key == key)
        )
        if existing_cfg is None:
            db.add(
                EstimationConfig(
                    config_key=key,
                    value=val,
                    unit=unit,
                    category=category,
                    justification=justification,
                    is_active=True,
                )
            )
        elif justification.startswith("UNCALIBRATED HEURISTIC:") and not existing_cfg.justification.startswith("UNCALIBRATED HEURISTIC:"):
            existing_cfg.justification = justification
    db.flush()

    # Check if demo rates already exist; seed once idempotently
    has_rate = db.scalar(select(RegionalRate.id).limit(1))
    if has_rate is not None:
        db.commit()
        return

    eff_date = date(2026, 12, 15)
    benefits_mult = Decimal("1.2000")
    overhead_mult = Decimal("1.1500")
    util_rate = Decimal("0.7500")
    work_hours = Decimal("1920.0000")

    for city, city_factor in INDIA_CITY_FACTORS:
        for role_code, base_inr in DEMO_BASE_INR_AGENCY.items():
            role = roles_by_code[role_code]
            for rate_type, type_factor in RATE_TYPE_FACTORS:
                hourly = (base_inr * city_factor * type_factor).quantize(Decimal("0.01"))
                db.add(
                    RegionalRate(
                        role_id=role.id,
                        source_id=source.id,
                        region="India",
                        city=city,
                        rate_type=rate_type,
                        currency="INR",
                        unit="hourly",
                        hourly_rate=hourly,
                        annual_salary=None,
                        collection_date=eff_date,
                        effective_date=eff_date,
                        verification_status="estimated",
                        is_demo=True,
                    )
                )

            # Employee rate derived transparently from placeholder annual salary
            annual_sal = (base_inr * Decimal("900") * city_factor).quantize(Decimal("0.01"))
            conv = convert_salary_to_productive_hourly_rate(
                annual_salary=annual_sal,
                benefits_multiplier=benefits_mult,
                overhead_multiplier=overhead_mult,
                utilization_rate=util_rate,
                annual_working_hours=work_hours,
            )
            db.add(
                RegionalRate(
                    role_id=role.id,
                    source_id=source.id,
                    region="India",
                    city=city,
                    rate_type=RateType.EMPLOYEE,
                    currency="INR",
                    unit="annual",
                    hourly_rate=conv.productive_hourly_rate,
                    annual_salary=annual_sal,
                    collection_date=eff_date,
                    effective_date=eff_date,
                    verification_status="estimated",
                    is_demo=True,
                )
            )

    # Seed United States (USD) DEMO rates so global selection also works out-of-the-box
    for role_code, base_inr in DEMO_BASE_INR_AGENCY.items():
        role = roles_by_code[role_code]
        base_usd = (base_inr / Decimal("25")).quantize(Decimal("0.01"))
        for rate_type, type_factor in RATE_TYPE_FACTORS:
            db.add(
                RegionalRate(
                    role_id=role.id,
                    source_id=source.id,
                    region="United States",
                    city=None,
                    rate_type=rate_type,
                    currency="USD",
                    unit="hourly",
                    hourly_rate=(base_usd * type_factor).quantize(Decimal("0.01")),
                    annual_salary=None,
                    collection_date=eff_date,
                    effective_date=eff_date,
                    verification_status="estimated",
                    is_demo=True,
                )
            )

    db.commit()
