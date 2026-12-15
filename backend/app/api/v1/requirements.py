from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.costing import ProjectModule, ProjectRequirement, ProjectTask
from app.models.project import Project
from app.models.user import User, UserRole
from app.schemas.requirement import (
    AnalyzeProjectRequest,
    ProjectRequirementResponse,
    ProjectRequirementUpdateRequest,
    ScopeBreakdownResponse,
    ScopeModuleResponse,
    ScopeTaskResponse,
    ScopeUpdateRequest,
)
from app.services.requirement_service import (
    analyze_project_requirements,
    generate_or_update_scope,
)

router = APIRouter(prefix="/projects", tags=["requirements-scope"])


def _get_org_project(db: Session, project_id: UUID, organization_id: UUID) -> Project:
    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == organization_id,
        )
    )
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


def _privacy_notice_for_provider(provider: str) -> str:
    if provider == "gemini":
        return (
            "Analyzed via Google Gemini free tier. Avoid pasting secrets, passwords, or PII in "
            "project descriptions."
        )
    if provider == "ollama":
        return "Analyzed locally via Ollama (no external API calls)."
    return "Analyzed locally via deterministic rules-only extractor (no external LLM calls)."


@router.post("/{project_id}/analyze", response_model=ProjectRequirementResponse)
def analyze_project(
    project_id: UUID,
    payload: AnalyzeProjectRequest,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)
    ),
    db: Session = Depends(get_db),
) -> ProjectRequirementResponse:
    project = _get_org_project(db, project_id, current_user.organization_id)
    req_row = analyze_project_requirements(
        db,
        project=project,
        current_user=current_user,
        description=payload.description,
        answers=payload.answers,
        preferred_provider=payload.provider,
        request=request,
    )
    res = ProjectRequirementResponse.model_validate(req_row)
    res.privacy_notice = _privacy_notice_for_provider(req_row.analyzer_provider)
    return res


@router.get("/{project_id}/requirements", response_model=ProjectRequirementResponse)
def get_project_requirements(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectRequirementResponse:
    _get_org_project(db, project_id, current_user.organization_id)
    req_row = db.scalar(
        select(ProjectRequirement)
        .where(
            ProjectRequirement.project_id == project_id,
            ProjectRequirement.organization_id == current_user.organization_id,
        )
        .order_by(ProjectRequirement.created_at.desc())
    )
    if req_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requirements not found for this project",
        )
    res = ProjectRequirementResponse.model_validate(req_row)
    res.privacy_notice = _privacy_notice_for_provider(req_row.analyzer_provider)
    return res


@router.put("/{project_id}/requirements", response_model=ProjectRequirementResponse)
def update_project_requirements(
    project_id: UUID,
    payload: ProjectRequirementUpdateRequest,
    current_user: User = Depends(
        require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)
    ),
    db: Session = Depends(get_db),
) -> ProjectRequirementResponse:
    project = _get_org_project(db, project_id, current_user.organization_id)
    req_row = db.scalar(
        select(ProjectRequirement)
        .where(
            ProjectRequirement.project_id == project_id,
            ProjectRequirement.organization_id == current_user.organization_id,
        )
        .order_by(ProjectRequirement.created_at.desc())
    )
    if req_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requirements not found for this project",
        )

    updates = payload.model_dump(exclude_unset=True)
    for field, val in updates.items():
        setattr(req_row, field, val)

    if "category" in updates and updates["category"]:
        project.category = updates["category"]
    if "region" in updates and updates["region"]:
        project.target_country = updates["region"]
    if "city" in updates:
        project.target_city = updates["city"]
    if "currency" in updates and updates["currency"]:
        project.currency = updates["currency"].upper()

    db.commit()
    db.refresh(req_row)
    res = ProjectRequirementResponse.model_validate(req_row)
    res.privacy_notice = _privacy_notice_for_provider(req_row.analyzer_provider)
    return res


@router.post("/{project_id}/scope", response_model=ScopeBreakdownResponse)
def save_project_scope(
    project_id: UUID,
    payload: ScopeUpdateRequest,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)
    ),
    db: Session = Depends(get_db),
) -> ScopeBreakdownResponse:
    project = _get_org_project(db, project_id, current_user.organization_id)
    try:
        modules, tasks = generate_or_update_scope(
            db,
            project=project,
            current_user=current_user,
            regenerate_from_requirements=payload.regenerate_from_requirements,
            custom_tasks=payload.tasks,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc

    return ScopeBreakdownResponse(
        project_id=project.id,
        modules=[ScopeModuleResponse.model_validate(m) for m in modules],
        tasks=[ScopeTaskResponse.model_validate(t) for t in tasks],
    )


@router.get("/{project_id}/scope", response_model=ScopeBreakdownResponse)
def get_project_scope(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScopeBreakdownResponse:
    project = _get_org_project(db, project_id, current_user.organization_id)
    modules = db.scalars(
        select(ProjectModule)
        .where(ProjectModule.project_id == project.id)
        .order_by(ProjectModule.sort_order.asc())
    ).all()
    tasks = db.scalars(
        select(ProjectTask)
        .where(ProjectTask.project_id == project.id)
        .order_by(ProjectTask.created_at.asc())
    ).all()
    return ScopeBreakdownResponse(
        project_id=project.id,
        modules=[ScopeModuleResponse.model_validate(m) for m in modules],
        tasks=[ScopeTaskResponse.model_validate(t) for t in tasks],
    )
