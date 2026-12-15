from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FactorContributionSchema(BaseModel):
    factor: str
    weight: float
    raw_score: Optional[float] = None
    contribution: float
    status: str
    explanation: str


class CompanyServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    service_name: str
    category: str
    description: Optional[str] = None
    provenance_status: str
    source_url: str
    retrieved_at: date


class CompanyPortfolioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    item_type: str
    industry: Optional[str] = None
    technologies: List[str]
    summary: Optional[str] = None
    source_url: str
    retrieved_at: date
    provenance_status: str


class CompanyReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    platform: str
    rating: Decimal
    review_count: int
    review_date: date
    source_url: str
    retrieved_at: date
    credibility_note: Optional[str] = None
    provenance_status: str


class CompanyCertificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    issuer: Optional[str] = None
    valid_until: Optional[date] = None
    source_url: str
    retrieved_at: date
    provenance_status: str


class CompanySummaryResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    official_website: Optional[str] = None
    country: str
    city: Optional[str] = None
    company_category: str
    industry_focus: List[str]
    technology_specialization: List[str]
    public_team_size: Optional[str] = None
    years_experience: Optional[int] = None
    delivery_model: Optional[str] = None
    support_model: Optional[str] = None
    public_pricing_min: Optional[Decimal] = None
    public_pricing_max: Optional[Decimal] = None
    public_pricing_currency: Optional[str] = None
    verification_status: str
    last_verified_at: Optional[date] = None
    is_demo: bool
    overall_score: float
    data_coverage_pct: float
    factor_contributions: List[FactorContributionSchema]


class CompanyDetailResponse(CompanySummaryResponse):
    headquarters: Optional[str] = None
    public_partnerships: List[str]
    public_client_references: List[str]
    public_pricing_note: Optional[str] = None
    public_contact_email: Optional[str] = None
    public_contact_phone: Optional[str] = None
    source_urls: List[str]
    field_provenance: Dict[str, Any]
    services: List[CompanyServiceResponse]
    portfolio: List[CompanyPortfolioResponse]
    reviews: List[CompanyReviewResponse]
    certifications: List[CompanyCertificationResponse]
    updated_at: datetime


class CompanyListResponse(BaseModel):
    items: List[CompanySummaryResponse]
    total: int
    page: int
    page_size: int


class CompanyCompareRequest(BaseModel):
    company_ids: List[UUID] = Field(min_length=2, max_length=5)
    target_technology: Optional[str] = None
    target_category: Optional[str] = None
    target_country: Optional[str] = None
    target_city: Optional[str] = None


class CompanyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    official_website: Optional[str] = None
    country: str = Field(min_length=2, max_length=100)
    city: Optional[str] = None
    company_category: str = Field(min_length=2, max_length=120)
    industry_focus: List[str] = Field(default_factory=list)
    technology_specialization: List[str] = Field(default_factory=list)
    public_team_size: Optional[str] = None
    years_experience: Optional[int] = Field(default=None, ge=0, le=200)
    delivery_model: Optional[str] = None
    support_model: Optional[str] = None
    source_url: str = Field(min_length=4, max_length=500)
    retrieved_at: date
    provenance_status: str = Field(
        default="self_reported",
        pattern="^(verified|self_reported|third_party|estimated|unavailable)$",
    )
    is_demo: bool = False


class CompanyVerifyRequest(BaseModel):
    verification_status: str = Field(
        pattern="^(verified|self_reported|third_party|estimated|unavailable)$"
    )
    evidence_url: Optional[str] = None
    notes: Optional[str] = None
