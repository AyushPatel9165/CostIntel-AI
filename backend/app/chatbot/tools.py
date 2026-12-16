from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.chatbot.guards import sanitize_untrusted_text
from app.models.company import Company
from app.models.costing import CostEstimate, ProjectRequirement, ProjectTask
from app.models.project import Project
from app.models.quotation import Quotation, RiskFinding
from app.models.user import User
from app.services.company_scoring import compute_company_score, load_company_weights
from app.services.cost_estimation_service import create_and_persist_estimate
from app.services.rag_service import BaseEmbedder, search_knowledge
from app.services.requirement_service import (
    analyze_project_requirements,
    generate_or_update_scope,
)


def tool_analyze_requirements(
    db: Session, *, project: Project, user: User, description: str
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    req = analyze_project_requirements(
        db,
        project=project,
        current_user=user,
        description=description,
        preferred_provider="rules_only",
    )
    out = {
        "requirement_id": str(req.id),
        "category": req.category,
        "modules": req.modules,
        "integrations": req.integrations,
        "complexity_level": req.complexity_level,
        "security_level": req.security_level,
        "data_volume": req.data_volume,
        "missing_fields": req.missing_fields,
        "follow_up_questions": req.follow_up_questions,
    }
    sources = [{"type": "requirement", "id": str(req.id), "label": f"ProjectRequirement ({req.category})"}]
    return out, sources, {}


def tool_generate_scope(
    db: Session, *, project: Project, user: User
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    req = db.scalar(
        select(ProjectRequirement)
        .where(
            ProjectRequirement.project_id == project.id,
            ProjectRequirement.organization_id == user.organization_id,
        )
        .order_by(ProjectRequirement.created_at.desc())
    )
    if req is None:
        return {"available": False, "message": "No structured requirements found for this project yet."}, [], {}

    modules, tasks = generate_or_update_scope(
        db, project=project, current_user=user, regenerate_from_requirements=True
    )
    total_hours = sum(float(t.estimated_hours) for t in tasks)
    out = {
        "available": True,
        "module_count": len(modules),
        "task_count": len(tasks),
        "total_base_hours": total_hours,
        "tasks": [
            {"title": t.title, "role_code": t.role_code, "estimated_hours": float(t.estimated_hours)}
            for t in tasks[:12]
        ],
    }
    sources = [{"type": "scope", "id": str(project.id), "label": "Deterministic WBS Engine"}]
    return out, sources, {}


def tool_cost_estimation(
    db: Session, *, project: Project, user: User, user_text: str
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    est = db.scalar(
        select(CostEstimate)
        .where(
            CostEstimate.project_id == project.id,
            CostEstimate.organization_id == user.organization_id,
        )
        .order_by(CostEstimate.created_at.desc())
        .limit(1)
    )
    if est is None:
        req = db.scalar(
            select(ProjectRequirement)
            .where(
                ProjectRequirement.project_id == project.id,
                ProjectRequirement.organization_id == user.organization_id,
            )
            .order_by(ProjectRequirement.created_at.desc())
        )
        if req is None:
            req = analyze_project_requirements(
                db,
                project=project,
                current_user=user,
                description=user_text,
                preferred_provider="rules_only",
            )
        complexity = req.complexity_level if req.complexity_level in {"low", "medium", "high", "enterprise"} else "medium"
        security = req.security_level if req.security_level in {"standard", "enhanced", "regulated"} else "standard"
        volume = req.data_volume if req.data_volume in {"low", "medium", "high", "enterprise"} else "medium"
        est = create_and_persist_estimate(
            db,
            project=project,
            current_user=user,
            category=req.category,
            business_objective=req.business_objective,
            modules=req.modules,
            integrations=req.integrations,
            complexity_level=complexity,
            security_level=security,
            data_volume=volume,
            availability_tier=req.availability_tier,
            deployment_type=req.deployment_type,
            region=project.target_country or "India",
            city=project.target_city or "Bengaluru",
            rate_type=req.rate_type or "agency",
            currency=project.currency or "INR",
            strict_rates=False,
        )

    sc_min = est.scenarios["minimum"]
    sc_exp = est.scenarios["expected"]
    sc_prem = est.scenarios["premium"]
    wbs = sc_exp.get("wbs_tasks") or []
    missing_roles = sorted({str(t.get("role_code")) for t in wbs if t.get("rate_missing")})
    is_partial = est.missing_rates_count > 0 or len(missing_roles) > 0
    out = {
        "available": True,
        "estimate_id": str(est.id),
        "currency": est.currency,
        "region": est.region,
        "city": est.city,
        "rate_type": est.rate_type,
        "confidence_level": est.confidence_level,
        "uses_demo_rates": est.uses_demo_rates,
        "is_partial": is_partial,
        "estimate_status": "partial" if is_partial else "complete",
        "missing_roles": missing_roles,
        "minimum_cost": sc_min["total_project_cost"],
        "expected_cost": sc_exp["total_project_cost"],
        "premium_cost": sc_prem["total_project_cost"],
        "expected_timeline_weeks": sc_exp["timeline_weeks"],
        "recurring_monthly_cost": sc_exp["recurring_monthly_cost"],
        "annual_cost": sc_exp["annual_cost"],
        "warnings": est.warnings,
    }
    sources = [
        {
            "type": "cost_estimate",
            "id": str(est.id),
            "label": f"Deterministic CostEstimate ({est.currency}, {est.confidence_level} confidence)",
        }
    ]
    cards = {"estimate_card": out}
    return out, sources, cards


def tool_company_intelligence(
    db: Session, *, user_text: str
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    companies = db.scalars(
        select(Company)
        .options(
            selectinload(Company.services),
            selectinload(Company.locations),
            selectinload(Company.portfolio),
            selectinload(Company.reviews),
            selectinload(Company.certifications),
        )
        .limit(10)
    ).all()
    if not companies:
        return {"available": False, "message": "I do not have any company records in the database yet."}, [], {}

    weights = load_company_weights(db)
    ranked = []
    for c in companies:
        sc = compute_company_score(c, weights=weights)
        ranked.append(
            {
                "id": str(c.id),
                "name": sanitize_untrusted_text(c.name) if not c.is_demo else c.name,
                "raw_name": c.name,
                "country": c.country,
                "city": c.city,
                "category": c.company_category,
                "verification_status": c.verification_status,
                "is_demo": c.is_demo,
                "overall_score": sc.overall_score,
                "data_coverage_pct": sc.data_coverage_pct,
            }
        )
    ranked.sort(key=lambda x: x["overall_score"], reverse=True)
    top = ranked[:3]
    sources = [
        {"type": "company", "id": item["id"], "label": f"{item['raw_name']} ({item['verification_status']})"}
        for item in top
    ]
    return {"available": True, "companies": top}, sources, {"company_cards": top}


def tool_quotation_analysis(
    db: Session, *, project: Optional[Project], user: User
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    if project is None:
        return {"available": False, "message": "Select or link a project to analyze quotations."}, [], {}

    quote = db.scalar(
        select(Quotation)
        .options(selectinload(Quotation.findings))
        .where(
            Quotation.project_id == project.id,
            Quotation.organization_id == user.organization_id,
        )
        .order_by(Quotation.created_at.desc())
        .limit(1)
    )
    if quote is None:
        return {"available": False, "message": "I do not have any uploaded quotations for this project yet."}, [], {}

    out = {
        "available": True,
        "quotation_id": str(quote.id),
        "vendor_name_untrusted": sanitize_untrusted_text(quote.vendor_name),
        "quoted_amount": float(quote.quoted_amount) if quote.quoted_amount is not None else None,
        "currency": quote.currency,
        "status": quote.status,
        "comparison_summary": quote.comparison_summary,
        "findings": [
            {
                "finding_type": f.finding_type,
                "severity": f.severity,
                "title": f.title,
                "suggested_question": f.suggested_question,
            }
            for f in quote.findings
        ],
    }
    sources = [
        {"type": "quotation", "id": str(quote.id), "label": f"Quotation ({quote.status})"}
    ]
    return out, sources, {"quotation_card": out}


def tool_risk_analysis(
    db: Session, *, project: Optional[Project], user: User
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    if project is None:
        return {"available": False, "message": "Select a project to review technical & quotation risks."}, [], {}

    risks = db.scalars(
        select(RiskFinding)
        .where(
            RiskFinding.project_id == project.id,
            RiskFinding.organization_id == user.organization_id,
        )
        .order_by(RiskFinding.created_at.desc())
        .limit(15)
    ).all()
    if not risks:
        return {"available": False, "message": "I do not have any risk findings recorded for this project yet."}, [], {}

    out = {
        "available": True,
        "risk_count": len(risks),
        "risks": [
            {
                "severity": r.severity,
                "title": r.title,
                "suggested_question": r.suggested_question,
            }
            for r in risks
        ],
    }
    sources = [{"type": "risk_findings", "id": str(project.id), "label": f"{len(risks)} RiskFinding(s)"}]
    return out, sources, {}


def tool_market_research(
    db: Session,
    *,
    user: User,
    query: str,
    embedder: Optional[BaseEmbedder] = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    resp = search_knowledge(
        db,
        query=query,
        organization_id=user.organization_id,
        user_id=user.id,
        top_k=3,
        embedder=embedder,
    )
    if not resp.found:
        return {
            "available": False,
            "mode": resp.mode,
            "semantic_available": resp.semantic_available,
            "message": "No relevant match found in verified sources.",
        }, [], {}

    formatted_hits = [
        {
            "document_id": h.document_id,
            "title": h.title,
            "source_url": h.source_url,
            "retrieved_at": h.retrieved_at,
            "verification_status": h.verification_status,
            "is_demo": h.is_demo,
            "page_or_section": h.page_or_section,
            "score": h.score,
            "excerpt": sanitize_untrusted_text(h.chunk_text),
        }
        for h in resp.hits
    ]
    sources = [
        {
            "type": "knowledge_document",
            "id": h.document_id,
            "label": h.title,
            "source_url": h.source_url,
            "retrieved_at": h.retrieved_at,
            "verification_status": h.verification_status,
            "is_demo": h.is_demo,
        }
        for h in resp.hits
    ]
    return {
        "available": True,
        "mode": resp.mode,
        "semantic_available": resp.semantic_available,
        "hits": formatted_hits,
    }, sources, {}
