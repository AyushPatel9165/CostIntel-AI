import re
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import client_ip_key, login_limiter, register_limiter
from app.core.security import create_access_token, hash_password, verify_password
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.schemas.auth import (
    LoginRequest,
    OrganizationResponse,
    PasswordChangeRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileUpdateRequest,
    UserResponse,
)
from app.services.audit import record_audit_log

router = APIRouter(prefix="/auth", tags=["auth"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return f"{base[:90]}-{uuid.uuid4().hex[:6]}"


def _set_auth_cookies(response: Response, access_token: str) -> str:
    settings = get_settings()
    csrf_token = secrets.token_urlsafe(32)
    max_age = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.is_cookie_secure,
        samesite=settings.COOKIE_SAMESITE,
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.is_cookie_secure,
        samesite=settings.COOKIE_SAMESITE,
        max_age=max_age,
        path="/",
    )
    return csrf_token


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(key=settings.AUTH_COOKIE_NAME, path="/")
    response.delete_cookie(key=settings.CSRF_COOKIE_NAME, path="/")


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Register a new organization and its initial owner user."""
    register_limiter.check(client_ip_key(request))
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
    csrf_token = _set_auth_cookies(response, token)
    return TokenResponse(
        access_token=token,
        csrf_token=csrf_token,
        user=UserResponse.model_validate(user),
        organization=OrganizationResponse.model_validate(org),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate user credentials and issue a JWT access token."""
    login_limiter.check(client_ip_key(request))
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
    csrf_token = _set_auth_cookies(response, token)
    return TokenResponse(
        access_token=token,
        csrf_token=csrf_token,
        user=UserResponse.model_validate(user),
        organization=OrganizationResponse.model_validate(user.organization),
    )


@router.post("/logout", response_model=dict)
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Clear auth & CSRF cookies and record logout audit event."""
    record_audit_log(
        db,
        action="auth.logout",
        resource_type="user",
        resource_id=str(current_user.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    _clear_auth_cookies(response)
    return {"status": "logged_out"}


@router.get("/me", response_model=dict)
def get_me(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
) -> dict:
    """Return the authenticated user, organization, and active CSRF token."""
    settings = get_settings()
    csrf_token = request.cookies.get(settings.CSRF_COOKIE_NAME)
    if not csrf_token:
        csrf_token = secrets.token_urlsafe(32)
        response.set_cookie(
            key=settings.CSRF_COOKIE_NAME,
            value=csrf_token,
            httponly=False,
            secure=settings.is_cookie_secure,
            samesite=settings.COOKIE_SAMESITE,
            max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            path="/",
        )
    return {
        "user": UserResponse.model_validate(current_user),
        "organization": OrganizationResponse.model_validate(current_user.organization),
        "csrf_token": csrf_token,
    }


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update authenticated user's profile and estimation/LLM preferences."""
    changed_fields = []
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
        changed_fields.append("full_name")
    if payload.llm_consent_default is not None:
        current_user.llm_consent_default = payload.llm_consent_default
        changed_fields.append("llm_consent_default")
    if payload.default_region is not None:
        current_user.default_region = payload.default_region.strip()
        changed_fields.append("default_region")
    if payload.default_city is not None:
        current_user.default_city = payload.default_city.strip() or None
        changed_fields.append("default_city")
    if payload.default_rate_type is not None:
        current_user.default_rate_type = payload.default_rate_type
        changed_fields.append("default_rate_type")

    record_audit_log(
        db,
        action="auth.profile_updated",
        resource_type="user",
        resource_id=str(current_user.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"changed_fields": changed_fields},
        request=request,
    )
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@router.post("/change-password", response_model=dict)
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Change the authenticated user's password after verifying current password."""
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password",
        )

    current_user.hashed_password = hash_password(payload.new_password)
    record_audit_log(
        db,
        action="auth.password_changed",
        resource_type="user",
        resource_id=str(current_user.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    return {"status": "password_updated"}
