from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.project import Project
from app.models.user import User, UserRole
from app.schemas.project import ProjectCreate, ProjectResponse
from app.services.audit import record_audit_log

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=List[ProjectResponse])
def list_projects(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ProjectResponse]:
    """List projects belonging to the authenticated user's organization."""
    projects = db.scalars(
        select(Project)
        .where(Project.organization_id == current_user.organization_id)
        .order_by(Project.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [ProjectResponse.model_validate(p) for p in projects]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)
    ),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    """Create a project inside the authenticated user's organization."""
    project = Project(
        organization_id=current_user.organization_id,
        created_by_user_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
        category=payload.category.strip(),
        target_country=payload.target_country.strip(),
        target_city=payload.target_city.strip() if payload.target_city else None,
        currency=payload.currency.strip().upper(),
    )
    db.add(project)
    db.flush()

    record_audit_log(
        db,
        action="project.create",
        resource_type="project",
        resource_id=str(project.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"name": project.name, "category": project.category},
        request=request,
    )
    db.commit()
    db.refresh(project)
    return ProjectResponse.model_validate(project)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    """Fetch a single project only if it belongs to the caller's organization."""
    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == current_user.organization_id,
        )
    )
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return ProjectResponse.model_validate(project)
