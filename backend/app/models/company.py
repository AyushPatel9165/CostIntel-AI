import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, utc_now


class Company(TimestampMixin, Base):
    """Independent public company intelligence profile with field-level provenance."""

    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    official_website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    headquarters: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    country: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    company_category: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    industry_focus: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    technology_specialization: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    public_team_size: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    years_experience: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    delivery_model: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    support_model: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    public_partnerships: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    public_client_references: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    public_pricing_min: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 2), nullable=True)
    public_pricing_max: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 2), nullable=True)
    public_pricing_currency: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    public_pricing_note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    public_contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    public_contact_phone: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    source_urls: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    field_provenance: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    verification_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="unavailable"
    )
    last_verified_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    import_batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )

    services: Mapped[List["CompanyService"]] = relationship(
        "CompanyService", back_populates="company", cascade="all, delete-orphan"
    )
    locations: Mapped[List["CompanyLocation"]] = relationship(
        "CompanyLocation", back_populates="company", cascade="all, delete-orphan"
    )
    portfolio: Mapped[List["CompanyPortfolio"]] = relationship(
        "CompanyPortfolio", back_populates="company", cascade="all, delete-orphan"
    )
    reviews: Mapped[List["CompanyReview"]] = relationship(
        "CompanyReview", back_populates="company", cascade="all, delete-orphan"
    )
    certifications: Mapped[List["CompanyCertification"]] = relationship(
        "CompanyCertification", back_populates="company", cascade="all, delete-orphan"
    )
    verifications: Mapped[List["CompanyVerification"]] = relationship(
        "CompanyVerification", back_populates="company", cascade="all, delete-orphan"
    )


class CompanyService(TimestampMixin, Base):
    __tablename__ = "company_services"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    service_name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    provenance_status: Mapped[str] = mapped_column(String(40), nullable=False, default="self_reported")
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    retrieved_at: Mapped[date] = mapped_column(Date, nullable=False)
    import_batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )

    company: Mapped["Company"] = relationship("Company", back_populates="services")


class CompanyLocation(TimestampMixin, Base):
    __tablename__ = "company_locations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_headquarters: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    provenance_status: Mapped[str] = mapped_column(String(40), nullable=False, default="self_reported")
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    retrieved_at: Mapped[date] = mapped_column(Date, nullable=False)
    import_batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="SET NULL"),
        nullable=True,
    )

    company: Mapped["Company"] = relationship("Company", back_populates="locations")


class CompanyPortfolio(TimestampMixin, Base):
    __tablename__ = "company_portfolio"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    item_type: Mapped[str] = mapped_column(String(40), nullable=False, default="portfolio")
    industry: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    technologies: Mapped[List[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    retrieved_at: Mapped[date] = mapped_column(Date, nullable=False)
    provenance_status: Mapped[str] = mapped_column(String(40), nullable=False, default="self_reported")
    import_batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )

    company: Mapped["Company"] = relationship("Company", back_populates="portfolio")


class CompanyReview(TimestampMixin, Base):
    __tablename__ = "company_reviews"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    platform: Mapped[str] = mapped_column(String(100), nullable=False)
    rating: Mapped[Decimal] = mapped_column(Numeric(3, 2), nullable=False)
    review_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    review_date: Mapped[date] = mapped_column(Date, nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    retrieved_at: Mapped[date] = mapped_column(Date, nullable=False)
    credibility_note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    provenance_status: Mapped[str] = mapped_column(String(40), nullable=False, default="third_party")
    import_batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )

    company: Mapped["Company"] = relationship("Company", back_populates="reviews")


class CompanyCertification(TimestampMixin, Base):
    __tablename__ = "company_certifications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    issuer: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    valid_until: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    retrieved_at: Mapped[date] = mapped_column(Date, nullable=False)
    provenance_status: Mapped[str] = mapped_column(String(40), nullable=False, default="verified")
    import_batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="SET NULL"),
        nullable=True,
    )

    company: Mapped["Company"] = relationship("Company", back_populates="certifications")


class CompanyVerification(Base):
    __tablename__ = "company_verification"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False)
    verified_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    evidence_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    company: Mapped["Company"] = relationship("Company", back_populates="verifications")
