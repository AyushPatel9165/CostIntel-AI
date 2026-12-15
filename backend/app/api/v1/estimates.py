from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.costing.engine import MissingRateError, TaskInput
from app.core.database import get_db
from app.models.costing import CostEstimate
from app.models.project import Project
from app.models.user import User, UserRole
from app.schemas.estimate import EstimateCreateRequest, EstimateResponse
from app.services.cost_estimation_service import create_and_persist_estimate

router = APIRouter(tags=["estimates"])


@router.post("/estimates", response_model=EstimateResponse, status_code=status.HTTP_201_CREATED)
def create_estimate(
    payload: EstimateCreateRequest,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)
    ),
    db: Session = Depends(get_db),
) -> EstimateResponse:
    """Run the deterministic cost estimation engine and persist the estimate."""
    if payload.project_id is not None:
        project = db.scalar(
            select(Project).where(
                Project.id == payload.project_id,
                Project.organization_id == current_user.organization_id,
            )
        )
        if project is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    else:
        if not payload.project_name:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Either project_id or project_name must be provided",
            )
        project = Project(
            organization_id=current_user.organization_id,
            created_by_user_id=current_user.id,
            name=payload.project_name.strip(),
            description=payload.business_objective,
            category=payload.category,
            target_country=payload.region,
            target_city=payload.city,
            currency=payload.currency.upper(),
        )
        db.add(project)
        db.flush()

    explicit_tasks = (
        [
            TaskInput(
                title=t.title,
                role_code=t.role_code,
                estimated_hours=t.estimated_hours,
                complexity=t.complexity,
                risk_allowance_hours=t.risk_allowance_hours,
                infrastructure_requirement=t.infrastructure_requirement,
                dependencies=t.dependencies,
            )
            for t in payload.explicit_tasks
        ]
        if payload.explicit_tasks
        else None
    )

    try:
        estimate = create_and_persist_estimate(
            db,
            project=project,
            current_user=current_user,
            category=payload.category,
            business_objective=payload.business_objective,
            modules=payload.modules,
            integrations=payload.integrations,
            complexity_level=payload.complexity_level,
            security_level=payload.security_level,
            data_volume=payload.data_volume,
            availability_tier=payload.availability_tier,
            deployment_type=payload.deployment_type,
            region=payload.region,
            city=payload.city,
            rate_type=payload.rate_type,
            currency=payload.currency,
            strict_rates=payload.strict_rates,
            explicit_tasks=explicit_tasks,
            request=request,
        )
    except MissingRateError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"message": str(exc), "missing_roles": exc.missing_roles},
        ) from exc

    return EstimateResponse.model_validate(estimate)


@router.get("/estimates/{estimate_id}", response_model=EstimateResponse)
def get_estimate(
    estimate_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EstimateResponse:
    """Fetch a single cost estimate scoped to the caller's organization."""
    estimate = db.scalar(
        select(CostEstimate).where(
            CostEstimate.id == estimate_id,
            CostEstimate.organization_id == current_user.organization_id,
        )
    )
    if estimate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Estimate not found")
    return EstimateResponse.model_validate(estimate)


@router.get("/projects/{project_id}/estimates", response_model=List[EstimateResponse])
def list_project_estimates(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[EstimateResponse]:
    """List all cost estimates for a project within the caller's organization."""
    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == current_user.organization_id,
        )
    )
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    estimates = db.scalars(
        select(CostEstimate)
        .where(
            CostEstimate.project_id == project_id,
            CostEstimate.organization_id == current_user.organization_id,
        )
        .order_by(CostEstimate.created_at.desc())
    ).all()
    return [EstimateResponse.model_validate(e) for e in estimates]
