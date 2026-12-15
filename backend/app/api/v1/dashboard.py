from collections import defaultdict
from decimal import Decimal
from typing import Dict, List, Set, Tuple

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.audit_log import AuditLog
from app.models.company import Company, CompanyVerification
from app.models.costing import CostEstimate, ProjectRequirement
from app.models.project import Project
from app.models.quotation import Quotation, RiskFinding
from app.models.user import User
from app.schemas.dashboard import (
    CategoryCostItem,
    CompanyComparisonActivity,
    ComplexityCountItem,
    CurrencyTotalItem,
    DashboardSummaryResponse,
    RecentEstimateItem,
    RecentQuotationItem,
    RegionalComparisonItem,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"))


def _scenario_total(estimate: CostEstimate, key: str) -> Decimal:
    scenario = (estimate.scenarios or {}).get(key) or {}
    raw = scenario.get("total_project_cost", 0)
    try:
        return Decimal(str(raw))
    except Exception:
        return Decimal("0.00")


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Return real organization-scoped dashboard analytics with strict currency separation."""
    org_id = current_user.organization_id

    projects = db.scalars(
        select(Project)
        .where(Project.organization_id == org_id)
        .order_by(Project.created_at.desc())
    ).all()
    project_map: Dict = {p.id: p for p in projects}

    estimates = db.scalars(
        select(CostEstimate)
        .where(CostEstimate.organization_id == org_id)
        .order_by(CostEstimate.created_at.desc())
    ).all()

    quotations = db.scalars(
        select(Quotation)
        .where(Quotation.organization_id == org_id)
        .order_by(Quotation.created_at.desc())
    ).all()

    requirements = db.scalars(
        select(ProjectRequirement).where(ProjectRequirement.organization_id == org_id)
    ).all()

    includes_demo_data = any(est.uses_demo_rates for est in estimates)

    # Currency-separated totals (never mix currencies)
    by_currency: Dict[str, List[Tuple[Decimal, bool]]] = defaultdict(list)
    by_cat_curr: Dict[Tuple[str, str], List[Tuple[Decimal, object]]] = defaultdict(list)
    by_region_curr: Dict[Tuple[str, str, str], List[Tuple[Decimal, bool]]] = defaultdict(list)

    for est in estimates:
        expected = _scenario_total(est, "expected")
        curr = (est.currency or "INR").upper()
        by_currency[curr].append((expected, est.uses_demo_rates))

        proj = project_map.get(est.project_id)
        cat = proj.category if proj else "Uncategorized"
        by_cat_curr[(cat, curr)].append((expected, est.project_id))

        city_key = est.city or ""
        by_region_curr[(est.region, city_key, curr)].append((expected, est.uses_demo_rates))

    currency_totals: List[CurrencyTotalItem] = []
    for curr in sorted(by_currency.keys()):
        items = by_currency[curr]
        vals = [v for v, _ in items]
        total_val = _q2(sum(vals, Decimal("0.00")))
        avg_val = _q2(total_val / Decimal(len(vals)))
        currency_totals.append(
            CurrencyTotalItem(
                currency=curr,
                estimate_count=len(vals),
                total_expected_value=total_val,
                average_expected_cost=avg_val,
                min_expected_cost=_q2(min(vals)),
                max_expected_cost=_q2(max(vals)),
                includes_demo_data=any(d for _, d in items),
            )
        )

    cost_breakdown_by_category: List[CategoryCostItem] = []
    for (cat, curr), items in sorted(by_cat_curr.items(), key=lambda x: (-len(x[1]), x[0][0])):
        vals = [v for v, _ in items]
        proj_ids: Set[object] = {pid for _, pid in items}
        total_val = _q2(sum(vals, Decimal("0.00")))
        cost_breakdown_by_category.append(
            CategoryCostItem(
                category=cat,
                currency=curr,
                project_count=len(proj_ids),
                estimate_count=len(vals),
                total_expected_cost=total_val,
                average_expected_cost=_q2(total_val / Decimal(len(vals))),
            )
        )

    regional_pricing_comparison: List[RegionalComparisonItem] = []
    for (region, city_key, curr), items in sorted(by_region_curr.items()):
        vals = [v for v, _ in items]
        total_val = sum(vals, Decimal("0.00"))
        regional_pricing_comparison.append(
            RegionalComparisonItem(
                region=region,
                city=city_key or None,
                currency=curr,
                estimate_count=len(vals),
                average_expected_cost=_q2(total_val / Decimal(len(vals))),
                uses_demo_rates=any(d for _, d in items),
            )
        )

    complexity_counts: Dict[str, int] = defaultdict(int)
    for req in requirements:
        complexity_counts[req.complexity_level or "unknown"] += 1
    complexity_distribution = [
        ComplexityCountItem(complexity=k, count=v)
        for k, v in sorted(complexity_counts.items())
    ]

    # Company comparison activity (org audit events + public company counts)
    total_companies = db.scalar(select(func.count(Company.id))) or 0
    demo_companies = (
        db.scalar(select(func.count(Company.id)).where(Company.is_demo.is_(True))) or 0
    )
    verified_companies = (
        db.scalar(
            select(func.count(CompanyVerification.id)).where(
                CompanyVerification.verification_status == "verified"
            )
        )
        or 0
    )
    comp_logs = db.scalars(
        select(AuditLog)
        .where(
            AuditLog.organization_id == org_id,
            AuditLog.action.ilike("company.%"),
        )
        .order_by(AuditLog.created_at.desc())
    ).all()

    company_activity = CompanyComparisonActivity(
        total_companies_in_db=int(total_companies),
        demo_companies_count=int(demo_companies),
        verified_companies_count=int(verified_companies),
        comparison_events_count=len(comp_logs),
        last_activity_at=comp_logs[0].created_at if comp_logs else None,
    )

    recent_estimates: List[RecentEstimateItem] = []
    for est in estimates[:10]:
        proj = project_map.get(est.project_id)
        recent_estimates.append(
            RecentEstimateItem(
                id=est.id,
                project_id=est.project_id,
                project_name=proj.name if proj else "Project",
                category=proj.category if proj else "Unknown",
                region=est.region,
                city=est.city,
                currency=est.currency,
                minimum_total=_q2(_scenario_total(est, "minimum")),
                expected_total=_q2(_scenario_total(est, "expected")),
                premium_total=_q2(_scenario_total(est, "premium")),
                confidence_level=est.confidence_level,
                uses_demo_rates=est.uses_demo_rates,
                created_at=est.created_at,
            )
        )

    # Finding counts per quotation
    q_ids = [q.id for q in quotations[:10]]
    findings_count_map: Dict[object, int] = defaultdict(int)
    if q_ids:
        rows = db.execute(
            select(RiskFinding.quotation_id, func.count(RiskFinding.id))
            .where(RiskFinding.quotation_id.in_(q_ids))
            .group_by(RiskFinding.quotation_id)
        ).all()
        for qid, cnt in rows:
            findings_count_map[qid] = int(cnt)

    recent_quotations: List[RecentQuotationItem] = []
    for q in quotations[:10]:
        proj = project_map.get(q.project_id)
        recent_quotations.append(
            RecentQuotationItem(
                id=q.id,
                project_id=q.project_id,
                project_name=proj.name if proj else "Project",
                vendor_name=q.vendor_name,
                quoted_amount=q.quoted_amount,
                currency=q.currency,
                status=q.status,
                findings_count=findings_count_map.get(q.id, 0),
                created_at=q.created_at,
            )
        )

    return DashboardSummaryResponse(
        is_empty=(len(projects) == 0 and len(estimates) == 0 and len(quotations) == 0),
        projects_analyzed=len(projects),
        estimates_count=len(estimates),
        quotations_count=len(quotations),
        includes_demo_data=includes_demo_data,
        currency_totals=currency_totals,
        cost_breakdown_by_category=cost_breakdown_by_category,
        regional_pricing_comparison=regional_pricing_comparison,
        complexity_distribution=complexity_distribution,
        company_comparison_activity=company_activity,
        recent_estimates=recent_estimates,
        recent_quotations=recent_quotations,
    )
