import enum
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, utc_now


class RateType(str, enum.Enum):
    EMPLOYEE = "employee"
    FREELANCER = "freelancer"
    AGENCY = "agency"
    CONSULTING = "consulting"
    ENTERPRISE = "enterprise"


class PricingSource(TimestampMixin, Base):
    """Provenance record for pricing benchmarks and demo placeholders."""

    __tablename__ = "pricing_sources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(80), nullable=False, default="demo_placeholder")
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    region: Mapped[str] = mapped_column(String(100), nullable=False, default="Global")
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    collection_date: Mapped[date] = mapped_column(Date, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(50), nullable=False, default="demo")
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    rates: Mapped[List["RegionalRate"]] = relationship("RegionalRate", back_populates="source")


class DeveloperRole(TimestampMixin, Base):
    """Normalized engineering, AI, design, and delivery roles."""

    __tablename__ = "developer_roles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="engineering")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    regional_rates: Mapped[List["RegionalRate"]] = relationship(
        "RegionalRate", back_populates="role"
    )


class RegionalRate(TimestampMixin, Base):
    """Region/city and engagement-type specific hourly/annual rates with full provenance."""

    __tablename__ = "regional_rates"
    __table_args__ = (
        Index("ix_regional_rates_lookup", "region", "city", "rate_type", "currency"),
        Index("ix_regional_rates_effective", "effective_date", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("developer_roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("pricing_sources.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    rate_type: Mapped[RateType] = mapped_column(
        SAEnum(RateType, name="rate_type", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="hourly")
    hourly_rate: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    annual_salary: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 2), nullable=True)
    sample_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    min_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    max_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    collection_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    expires_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="estimated"
    )
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    import_batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )

    role: Mapped["DeveloperRole"] = relationship("DeveloperRole", back_populates="regional_rates")
    source: Mapped["PricingSource"] = relationship("PricingSource", back_populates="rates")


class EstimationConfig(TimestampMixin, Base):
    """Explicit documented multipliers, ratios, and conversion parameters."""

    __tablename__ = "estimation_config"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    config_key: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    unit: Mapped[str] = mapped_column(String(40), nullable=False, default="ratio")
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="delivery")
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class ProjectRequirement(TimestampMixin, Base):
    """Structured project requirements feeding the deterministic WBS and cost engine."""

    __tablename__ = "project_requirements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    business_objective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    functional_requirements: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    non_functional_requirements: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    modules: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    user_roles: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    integrations: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    security_level: Mapped[str] = mapped_column(String(50), nullable=False, default="standard")
    complexity_level: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    data_volume: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    performance_requirements: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    scalability: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    availability_tier: Mapped[str] = mapped_column(String(50), nullable=False, default="standard")
    deployment_type: Mapped[str] = mapped_column(String(50), nullable=False, default="cloud")
    maintenance_requirements: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    missing_fields: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    follow_up_questions: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    analyzer_provider: Mapped[str] = mapped_column(
        String(50), nullable=False, default="rules_only"
    )
    rate_type: Mapped[str] = mapped_column(String(50), nullable=False, default="agency")
    region: Mapped[str] = mapped_column(String(100), nullable=False, default="India")
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")


class ProjectModule(TimestampMixin, Base):
    """Logical module inside a project's work breakdown structure."""

    __tablename__ = "project_modules"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_requirements.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    complexity: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class ProjectTask(TimestampMixin, Base):
    """Task-level WBS item with role, hours, complexity, rate, and risk allowance."""

    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    module_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_modules.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("developer_roles.id", ondelete="SET NULL"),
        nullable=True,
    )
    role_code: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    complexity: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    estimated_hours: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    hourly_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    risk_allowance_hours: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00")
    )
    infrastructure_requirement: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    dependencies: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )


class CostEstimate(TimestampMixin, Base):
    """Deterministic multi-scenario cost estimate snapshot for a project."""

    __tablename__ = "cost_estimates"
    __table_args__ = (Index("ix_cost_estimates_org_proj", "organization_id", "project_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    requirement_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_requirements.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    engine_version: Mapped[str] = mapped_column(String(40), nullable=False, default="deterministic-v1.0")
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    rate_type: Mapped[str] = mapped_column(String(50), nullable=False)
    confidence_level: Mapped[str] = mapped_column(String(30), nullable=False, default="low")
    data_coverage_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("0.00")
    )
    uses_demo_rates: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    missing_rates_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    warnings: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    scenarios: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    config_snapshot: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )

    components: Mapped[List["CostComponent"]] = relationship(
        "CostComponent", back_populates="estimate", cascade="all, delete-orphan"
    )


class CostComponent(Base):
    """Normalized line-item cost components for each estimate scenario."""

    __tablename__ = "cost_components"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    estimate_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("cost_estimates.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    scenario: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    component_group: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("1.00"))
    unit: Mapped[str] = mapped_column(String(40), nullable=False, default="unit")
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    source_label: Mapped[str] = mapped_column(String(120), nullable=False, default="DEMO - UNVERIFIED")
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    estimate: Mapped["CostEstimate"] = relationship("CostEstimate", back_populates="components")
