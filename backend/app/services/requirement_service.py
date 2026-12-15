from decimal import Decimal
from typing import Dict, List, Optional

from fastapi import Request
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.costing.wbs import COMPLEXITY_HOURS_FACTOR, build_deterministic_wbs
from app.llm.provider import LLMProvider, analyze_with_fallback, get_llm_provider
from app.models.costing import DeveloperRole, ProjectModule, ProjectRequirement, ProjectTask
from app.models.project import Project, ProjectStatus
from app.models.user import User
from app.schemas.requirement import ScopeTaskItem
from app.services.audit import record_audit_log


def _normalize_unknown(val: str, fallback: str) -> str:
    return val if val and val != "unknown" else fallback


def analyze_project_requirements(
    db: Session,
    *,
    project: Project,
    current_user: User,
    description: str,
    answers: Optional[Dict[str, str]] = None,
    preferred_provider: Optional[str] = None,
    provider_override: Optional[LLMProvider] = None,
    request: Optional[Request] = None,
) -> ProjectRequirement:
    """Analyze natural-language description into structured requirements (zero pricing)."""
    provider = provider_override or get_llm_provider(preferred_provider)
    structured, used_provider = analyze_with_fallback(
        description=description,
        answers=answers,
        provider=provider,
    )

    req_row = db.scalar(
        select(ProjectRequirement)
        .where(
            ProjectRequirement.project_id == project.id,
            ProjectRequirement.organization_id == current_user.organization_id,
        )
        .order_by(ProjectRequirement.created_at.desc())
    )
    if req_row is None:
        req_row = ProjectRequirement(
            project_id=project.id,
            organization_id=current_user.organization_id,
            category=structured.category,
            region=project.target_country,
            city=project.target_city,
            currency=project.currency,
            rate_type="agency",
        )
        db.add(req_row)

    req_row.category = structured.category
    req_row.business_objective = structured.business_objective
    req_row.raw_description = description
    req_row.functional_requirements = structured.functional_requirements
    req_row.non_functional_requirements = structured.non_functional_requirements
    req_row.modules = structured.modules
    req_row.user_roles = structured.user_roles
    req_row.integrations = structured.integrations
    req_row.security_level = structured.security_level
    req_row.complexity_level = structured.complexity_level
    req_row.data_volume = structured.data_volume
    req_row.performance_requirements = structured.performance_requirements
    req_row.scalability = structured.scalability
    req_row.availability_tier = structured.availability_tier
    req_row.deployment_type = structured.deployment_type
    req_row.maintenance_requirements = structured.maintenance_requirements
    req_row.missing_fields = structured.missing_fields
    req_row.follow_up_questions = structured.follow_up_questions
    req_row.analyzer_provider = used_provider

    project.category = structured.category
    project.description = structured.business_objective
    project.status = ProjectStatus.SCOPED

    record_audit_log(
        db,
        action="project.analyze_requirements",
        resource_type="project_requirement",
        resource_id=str(project.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"provider": used_provider, "missing_fields": structured.missing_fields},
        request=request,
    )
    db.commit()
    db.refresh(req_row)
    return req_row


def generate_or_update_scope(
    db: Session,
    *,
    project: Project,
    current_user: User,
    regenerate_from_requirements: bool = True,
    custom_tasks: Optional[List[ScopeTaskItem]] = None,
    request: Optional[Request] = None,
) -> tuple[List[ProjectModule], List[ProjectTask]]:
    """Generate or save editable WBS modules & tasks using deterministic WBS hours."""
    req_row = db.scalar(
        select(ProjectRequirement)
        .where(
            ProjectRequirement.project_id == project.id,
            ProjectRequirement.organization_id == current_user.organization_id,
        )
        .order_by(ProjectRequirement.created_at.desc())
    )
    if req_row is None:
        raise ValueError("Project requirements must be analyzed or created before generating scope")

    roles_lookup = {r.code: r.id for r in db.scalars(select(DeveloperRole)).all()}

    db.execute(delete(ProjectTask).where(ProjectTask.project_id == project.id))
    db.execute(delete(ProjectModule).where(ProjectModule.project_id == project.id))
    db.flush()

    saved_modules: List[ProjectModule] = []
    for idx, mod_name in enumerate(req_row.modules):
        if mod_name.strip():
            m = ProjectModule(
                project_id=project.id,
                requirement_id=req_row.id,
                name=mod_name.strip(),
                complexity=_normalize_unknown(req_row.complexity_level, "medium"),
                sort_order=idx,
            )
            db.add(m)
            saved_modules.append(m)
    db.flush()

    saved_tasks: List[ProjectTask] = []
    if custom_tasks is not None and not regenerate_from_requirements:
        for item in custom_tasks:
            # Deterministic base hours if omitted
            factor = COMPLEXITY_HOURS_FACTOR.get(item.complexity.lower(), Decimal("1.00"))
            hours = item.estimated_hours or (Decimal("32.00") * factor).quantize(Decimal("0.01"))
            risk = (
                item.risk_allowance_hours
                if item.risk_allowance_hours is not None
                else Decimal("4.00")
            )
            task = ProjectTask(
                project_id=project.id,
                module_id=None,
                role_id=roles_lookup.get(item.role_code),
                role_code=item.role_code,
                title=item.title.strip(),
                complexity=item.complexity,
                estimated_hours=hours,
                hourly_rate=None,
                risk_allowance_hours=risk,
                infrastructure_requirement=item.infrastructure_requirement,
                dependencies=item.dependencies,
            )
            db.add(task)
            saved_tasks.append(task)
    else:
        templates = build_deterministic_wbs(
            category=req_row.category,
            modules=req_row.modules,
            integrations=req_row.integrations,
            complexity_level=_normalize_unknown(req_row.complexity_level, "medium"),
            security_level=_normalize_unknown(req_row.security_level, "standard"),
            data_volume=_normalize_unknown(req_row.data_volume, "medium"),
        )
        for tpl in templates:
            task = ProjectTask(
                project_id=project.id,
                module_id=None,
                role_id=roles_lookup.get(tpl.role_code),
                role_code=tpl.role_code,
                title=tpl.title,
                complexity=tpl.complexity,
                estimated_hours=tpl.base_hours,
                hourly_rate=None,
                risk_allowance_hours=tpl.risk_allowance_hours,
                infrastructure_requirement=tpl.infrastructure_requirement,
                dependencies=tpl.dependencies,
            )
            db.add(task)
            saved_tasks.append(task)

    record_audit_log(
        db,
        action="project.scope_saved",
        resource_type="project",
        resource_id=str(project.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"task_count": len(saved_tasks), "regenerated": regenerate_from_requirements},
        request=request,
    )
    db.commit()
    for t in saved_tasks:
        db.refresh(t)
    return saved_modules, saved_tasks
