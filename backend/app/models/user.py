import enum
import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, Enum as SAEnum, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.organization import Organization
    from app.models.project import Project


class UserRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    ANALYST = "analyst"
    MEMBER = "member"
    VIEWER = "viewer"


class User(TimestampMixin, Base):
    """Application user scoped to a single organization."""

    __tablename__ = "users"
    __table_args__ = (Index("ix_users_org_role", "organization_id", "role"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=UserRole.MEMBER,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    llm_consent_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    default_region: Mapped[str] = mapped_column(String(100), nullable=False, default="India")
    default_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    default_rate_type: Mapped[str] = mapped_column(String(50), nullable=False, default="agency")

    organization: Mapped["Organization"] = relationship("Organization", back_populates="users")
    created_projects: Mapped[List["Project"]] = relationship(
        "Project", back_populates="created_by_user"
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="user")
