from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.schemas.auth import (
    InviteUserRequest,
    OrganizationResponse,
    RoleUpdateRequest,
    UserResponse,
)
from app.services.audit import record_audit_log

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("/current", response_model=OrganizationResponse)
def get_current_organization(current_user: User = Depends(get_current_user)) -> OrganizationResponse:
    """Return the current user's organization."""
    return OrganizationResponse.model_validate(current_user.organization)


@router.get("/users", response_model=List[UserResponse])
def list_organization_users(
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> List[UserResponse]:
    """List users within the caller's organization only."""
    users = db.scalars(
        select(User)
        .where(User.organization_id == current_user.organization_id)
        .order_by(User.created_at.asc())
    ).all()
    return [UserResponse.model_validate(u) for u in users]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_organization_user(
    payload: InviteUserRequest,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Create a user inside the caller's organization."""
    if payload.role == UserRole.OWNER and current_user.role != UserRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an owner can assign the owner role",
        )

    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = User(
        organization_id=current_user.organization_id,
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.flush()

    record_audit_log(
        db,
        action="organization.user_created",
        resource_type="user",
        resource_id=str(user.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"email": user.email, "role": user.role.value},
        request=request,
    )
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.patch("/users/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: UUID,
    payload: RoleUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update a user's role strictly within the caller's organization."""
    target = db.scalar(
        select(User).where(
            User.id == user_id,
            User.organization_id == current_user.organization_id,
        )
    )
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if payload.role == UserRole.OWNER and current_user.role != UserRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an owner can assign the owner role",
        )

    previous_role = target.role.value
    target.role = payload.role
    record_audit_log(
        db,
        action="organization.user_role_updated",
        resource_type="user",
        resource_id=str(target.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"from_role": previous_role, "to_role": payload.role.value},
        request=request,
    )
    db.commit()
    db.refresh(target)
    return UserResponse.model_validate(target)
