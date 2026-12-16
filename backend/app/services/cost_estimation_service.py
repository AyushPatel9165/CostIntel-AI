from dataclasses import asdict
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import Request
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.costing.engine import (
    ConfigItem,
    CostEngineInput,
    CostEngineOutput,
    RateEntry,
    TaskInput,
    calculate_project_estimate,
)
from app.models.costing import (
    CostComponent,
    CostEstimate,
    DeveloperRole,
    EstimationConfig,
    PricingSource,
    ProjectModule,
    ProjectRequirement,
    ProjectTask,
    RateType,
    RegionalRate,
)
from app.models.project import Project, ProjectStatus
from app.models.user import User
from app.services.audit import record_audit_log


def load_config_map(db: Session) -> Dict[str, ConfigItem]:
    rows = db.scalars(select(EstimationConfig).where(EstimationConfig.is_active.is_(True))).all()
    return {
        r.config_key: ConfigItem(
            key=r.config_key,
            value=Decimal(str(r.value)),
            unit=r.unit,
            justification=r.justification,
        )
        for r in rows
    }


def load_rates_for_market(
    db: Session,
    *,
    region: str,
    city: Optional[str],
    rate_type: str,
    currency: str,
    as_of_date: Optional[date] = None,
) -> Dict[str, RateEntry]:
    """Resolve latest effective, non-expired DB rates for (region, city, rate_type, currency).

    Never invents a rate and never silently falls back to 'Other':
    when a requested city is missing and an 'Other' / region-wide fallback is used,
    records an explicit fallback_used warning on the RateEntry.
    """
    rt_enum = RateType(rate_type.lower())
    curr = currency.upper()
    ref_date = as_of_date or date.today()

    stmt = (
        select(RegionalRate, DeveloperRole, PricingSource)
        .join(DeveloperRole, RegionalRate.role_id == DeveloperRole.id)
        .join(PricingSource, RegionalRate.source_id == PricingSource.id)
        .where(
            RegionalRate.region == region,
            RegionalRate.rate_type == rt_enum,
            RegionalRate.currency == curr,
            RegionalRate.effective_date <= ref_date,
            or_(RegionalRate.expires_at.is_(None), RegionalRate.expires_at >= ref_date),
            DeveloperRole.is_active.is_(True),
        )
        .order_by(
            RegionalRate.is_demo.asc(),
            RegionalRate.effective_date.desc(),
            RegionalRate.created_at.desc(),
        )
    )
    rows = db.execute(stmt).all()

    exact_city: Dict[str, RateEntry] = {}
    fallback_other: Dict[str, RateEntry] = {}
    region_wide: Dict[str, RateEntry] = {}

    for rr, role, src in rows:
        is_demo = bool(rr.is_demo or src.is_demo)
        verif = rr.verification_status or src.verification_status or "estimated"
        col_date = str(rr.collection_date or src.collection_date)

        if city and rr.city and rr.city.lower() == city.lower():
            if role.code not in exact_city:
                exact_city[role.code] = RateEntry(
                    role_code=role.code,
                    role_name=role.name,
                    hourly_rate=Decimal(str(rr.hourly_rate)),
                    currency=rr.currency,
                    source_label=src.name,
                    is_demo=is_demo,
                    matched_city=rr.city,
                    verification_status=verif,
                    source_url=src.source_url,
                    collection_date=col_date,
                    fallback_used=None,
                )
        elif rr.city and rr.city.lower() in {"other", "other cities"}:
            if role.code not in fallback_other:
                fb_msg = (
                    f"Fallback rate used for {role.code}: requested city '{city}' not found, "
                    f"used '{rr.city}'."
                    if city
                    else None
                )
                fallback_other[role.code] = RateEntry(
                    role_code=role.code,
                    role_name=role.name,
                    hourly_rate=Decimal(str(rr.hourly_rate)),
                    currency=rr.currency,
                    source_label=src.name,
                    is_demo=is_demo,
                    matched_city=rr.city,
                    verification_status=verif,
                    source_url=src.source_url,
                    collection_date=col_date,
                    fallback_used=fb_msg,
                )
        elif rr.city is None:
            if role.code not in region_wide:
                fb_msg = (
                    f"Fallback rate used for {role.code}: requested city '{city}' not found, "
                    f"used region-wide rate."
                    if city
                    else None
                )
                region_wide[role.code] = RateEntry(
                    role_code=role.code,
                    role_name=role.name,
                    hourly_rate=Decimal(str(rr.hourly_rate)),
                    currency=rr.currency,
                    source_label=src.name,
                    is_demo=is_demo,
                    matched_city=None,
                    verification_status=verif,
                    source_url=src.source_url,
                    collection_date=col_date,
                    fallback_used=fb_msg,
                )

    merged = dict(region_wide)
    if city:
        for rc, entry in fallback_other.items():
            if rc not in merged or merged[rc].is_demo or not entry.is_demo:
                merged[rc] = entry
    merged.update(exact_city)
    return merged


def _serialize_output(output: CostEngineOutput) -> Dict[str, Any]:
    scenarios_json: Dict[str, Any] = {}
    for key, sc in output.scenarios.items():
        d = asdict(sc)
        for k, v in list(d.items()):
            if isinstance(v, Decimal):
                d[k] = float(v)
        for task in d["wbs_tasks"]:
            for tk, tv in list(task.items()):
                if isinstance(tv, Decimal):
                    task[tk] = float(tv)
        scenarios_json[key] = d
    return scenarios_json


def create_and_persist_estimate(
    db: Session,
    *,
    project: Project,
    current_user: User,
    category: str,
    business_objective: Optional[str],
    modules: List[str],
    integrations: List[str],
    complexity_level: str,
    security_level: str,
    data_volume: str,
    availability_tier: str,
    deployment_type: str,
    region: str,
    city: Optional[str],
    rate_type: str,
    currency: str,
    strict_rates: bool,
    explicit_tasks: Optional[List[TaskInput]] = None,
    request: Optional[Request] = None,
) -> CostEstimate:
    """Run deterministic costing engine and persist requirements, WBS, estimate, and components."""
    config_map = load_config_map(db)
    rates_by_role = load_rates_for_market(
        db,
        region=region,
        city=city,
        rate_type=rate_type,
        currency=currency,
    )

    engine_input = CostEngineInput(
        category=category,
        region=region,
        city=city,
        rate_type=rate_type,
        currency=currency,
        complexity_level=complexity_level,
        security_level=security_level,
        data_volume=data_volume,
        modules=modules,
        integrations=integrations,
        explicit_tasks=explicit_tasks,
        strict_rates=strict_rates,
    )
    output = calculate_project_estimate(
        engine_input=engine_input,
        rates_by_role=rates_by_role,
        config_map=config_map,
    )

    req_row = ProjectRequirement(
        project_id=project.id,
        organization_id=current_user.organization_id,
        category=category,
        business_objective=business_objective,
        modules=modules,
        integrations=integrations,
        security_level=security_level,
        complexity_level=complexity_level,
        data_volume=data_volume,
        availability_tier=availability_tier,
        deployment_type=deployment_type,
        rate_type=rate_type,
        region=region,
        city=city,
        currency=currency.upper(),
    )
    db.add(req_row)
    db.flush()

    for idx, mod_name in enumerate(modules):
        if mod_name.strip():
            db.add(
                ProjectModule(
                    project_id=project.id,
                    requirement_id=req_row.id,
                    name=mod_name.strip(),
                    complexity=complexity_level,
                    sort_order=idx,
                )
            )

    roles_lookup = {
        r.code: r.id
        for r in db.scalars(select(DeveloperRole)).all()
    }
    expected_sc = output.scenarios["expected"]
    for t in expected_sc.wbs_tasks:
        db.add(
            ProjectTask(
                project_id=project.id,
                module_id=None,
                role_id=roles_lookup.get(t.role_code),
                role_code=t.role_code,
                title=t.title,
                complexity=t.complexity,
                estimated_hours=t.base_hours,
                hourly_rate=t.hourly_rate,
                risk_allowance_hours=t.risk_allowance_hours,
                infrastructure_requirement=t.infrastructure_requirement,
                dependencies=t.dependencies,
            )
        )

    scenarios_json = _serialize_output(output)
    estimate = CostEstimate(
        project_id=project.id,
        organization_id=current_user.organization_id,
        requirement_id=req_row.id,
        created_by_user_id=current_user.id,
        engine_version=output.engine_version,
        currency=output.currency,
        region=output.region,
        city=output.city,
        rate_type=output.rate_type,
        confidence_level=output.confidence_level,
        data_coverage_pct=output.data_coverage_pct,
        uses_demo_rates=output.uses_demo_rates,
        missing_rates_count=len(output.missing_rates),
        warnings=output.warnings,
        scenarios=scenarios_json,
        config_snapshot=output.config_snapshot,
    )
    db.add(estimate)
    db.flush()

    for sc_name, sc in output.scenarios.items():
        component_rows = [
            ("human_resources", "Development (Role Hours x Rate)", sc.total_hours, "hours", sc.development_cost),
            ("infrastructure", "Infrastructure Setup", Decimal("1.00"), "setup", sc.infrastructure_setup),
            ("software_services", "Software Licenses", Decimal("1.00"), "package", sc.software_licenses),
            ("software_services", "Third-Party Services", Decimal("1.00"), "package", sc.third_party_services),
            ("delivery_expenses", "QA & Testing", Decimal("1.00"), "phase", sc.qa_and_testing),
            ("delivery_expenses", "Project Management", Decimal("1.00"), "phase", sc.project_management),
            ("delivery_expenses", "Deployment", Decimal("1.00"), "phase", sc.deployment),
            ("delivery_expenses", "Contingency", Decimal("1.00"), "buffer", sc.contingency),
            ("delivery_expenses", "Applicable Taxes", Decimal("1.00"), "tax", sc.applicable_taxes),
        ]
        for group, name, qty, unit, total in component_rows:
            unit_cost = (total / qty).quantize(Decimal("0.01")) if qty > 0 else Decimal("0.00")
            db.add(
                CostComponent(
                    estimate_id=estimate.id,
                    scenario=sc_name,
                    component_group=group,
                    name=name,
                    quantity=qty,
                    unit=unit,
                    unit_cost=unit_cost,
                    total_cost=total,
                    source_label="DEMO - UNVERIFIED" if output.uses_demo_rates else "VERIFIED",
                    is_demo=output.uses_demo_rates,
                )
            )

    project.status = ProjectStatus.ESTIMATED
    record_audit_log(
        db,
        action="estimate.calculate",
        resource_type="cost_estimate",
        resource_id=str(estimate.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={
            "project_id": str(project.id),
            "region": region,
            "city": city,
            "rate_type": rate_type,
            "currency": currency,
            "uses_demo_rates": output.uses_demo_rates,
        },
        request=request,
    )
    db.commit()
    db.refresh(estimate)
    return estimate
