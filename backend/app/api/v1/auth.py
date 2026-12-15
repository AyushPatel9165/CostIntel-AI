import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.schemas.auth import (
    LoginRequest,
    OrganizationResponse,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.audit import record_audit_log

router = APIRouter(prefix="/auth", tags=["auth"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return f"{base[:90]}-{uuid.uuid4().hex[:6]}"


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Register a new organization and its initial owner user."""
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    org = Organization(
        name=payload.organization_name.strip(),
        slug=_slugify(payload.organization_name),
        country=payload.country.strip(),
        city=payload.city.strip() if payload.city else None,
    )
    db.add(org)
    db.flush()

    user = User(
        organization_id=org.id,
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=UserRole.OWNER,
    )
    db.add(user)
    db.flush()

    record_audit_log(
        db,
        action="auth.register",
        resource_type="user",
        resource_id=str(user.id),
        organization_id=org.id,
        user_id=user.id,
        details={"email": user.email, "organization": org.name},
        request=request,
    )
    db.commit()
    db.refresh(user)
    db.refresh(org)

    token = create_access_token(
        subject=str(user.id),
        organization_id=str(org.id),
        role=user.role.value,
    )
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
        organization=OrganizationResponse.model_validate(org),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate user credentials and issue a JWT access token."""
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active or not user.organization.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account or organization is disabled",
        )

    record_audit_log(
        db,
        action="auth.login",
        resource_type="user",
        resource_id=str(user.id),
        organization_id=user.organization_id,
        user_id=user.id,
        request=request,
    )
    db.commit()

    token = create_access_token(
        subject=str(user.id),
        organization_id=str(user.organization_id),
        role=user.role.value,
    )
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
        organization=OrganizationResponse.model_validate(user.organization),
    )


@router.get("/me", response_model=dict)
def get_me(current_user: User = Depends(get_current_user)) -> dict:
    """Return the authenticated user and their organization."""
    return {
        "user": UserResponse.model_validate(current_user),
        "organization": OrganizationResponse.model_validate(current_user.organization),
    }
