from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.company import Company
from app.models.user import User
from app.schemas.company import (
    CompanyCertificationResponse,
    CompanyCompareRequest,
    CompanyDetailResponse,
    CompanyListResponse,
    CompanyPortfolioResponse,
    CompanyReviewResponse,
    CompanyServiceResponse,
    CompanySummaryResponse,
    FactorContributionSchema,
)
from app.services.company_scoring import compute_company_score, load_company_weights

router = APIRouter(prefix="/companies", tags=["companies"])


def _to_summary(
    c: Company,
    weights: dict,
    *,
    target_technology: Optional[str] = None,
    target_category: Optional[str] = None,
    target_country: Optional[str] = None,
    target_city: Optional[str] = None,
) -> CompanySummaryResponse:
    score = compute_company_score(
        c,
        weights=weights,
        target_technology=target_technology,
        target_category=target_category,
        target_country=target_country,
        target_city=target_city,
    )
    return CompanySummaryResponse(
        id=c.id,
        name=c.name,
        slug=c.slug,
        official_website=c.official_website,
        country=c.country,
        city=c.city,
        company_category=c.company_category,
        industry_focus=c.industry_focus,
        technology_specialization=c.technology_specialization,
        public_team_size=c.public_team_size,
        years_experience=c.years_experience,
        delivery_model=c.delivery_model,
        support_model=c.support_model,
        public_pricing_min=c.public_pricing_min,
        public_pricing_max=c.public_pricing_max,
        public_pricing_currency=c.public_pricing_currency,
        verification_status=c.verification_status,
        last_verified_at=c.last_verified_at,
        is_demo=c.is_demo,
        overall_score=score.overall_score,
        data_coverage_pct=score.data_coverage_pct,
        factor_contributions=[
            FactorContributionSchema(
                factor=fc.factor,
                weight=fc.weight,
                raw_score=fc.raw_score,
                contribution=fc.contribution,
                status=fc.status,
                explanation=fc.explanation,
            )
            for fc in score.factor_contributions
        ],
    )


@router.get("", response_model=CompanyListResponse)
def discover_companies(
    industry: Optional[str] = Query(default=None),
    service: Optional[str] = Query(default=None),
    technology: Optional[str] = Query(default=None),
    country: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    size: Optional[str] = Query(default=None),
    certification: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    budget_max: Optional[float] = Query(default=None),
    min_experience: Optional[int] = Query(default=None),
    include_demo: bool = Query(default=True),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyListResponse:
    stmt = (
        select(Company)
        .options(
            selectinload(Company.services),
            selectinload(Company.locations),
            selectinload(Company.portfolio),
            selectinload(Company.reviews),
            selectinload(Company.certifications),
        )
        .order_by(Company.name.asc())
    )
    if country:
        stmt = stmt.where(Company.country == country)
    if city:
        stmt = stmt.where(Company.city == city)
    if category:
        stmt = stmt.where(Company.company_category == category)
    if not include_demo:
        stmt = stmt.where(Company.is_demo.is_(False))

    all_companies = db.scalars(stmt).all()
    filtered: List[Company] = []
    for c in all_companies:
        if industry and not any(industry.lower() in i.lower() for i in c.industry_focus):
            continue
        if service and not any(service.lower() in s.service_name.lower() for s in c.services):
            continue
        if technology and not any(
            technology.lower() in t.lower() for t in c.technology_specialization
        ):
            continue
        if size and (not c.public_team_size or size.lower() not in c.public_team_size.lower()):
            continue
        if certification and not any(
            certification.lower() in cert.name.lower() for cert in c.certifications
        ):
            continue
        if budget_max is not None:
            if c.public_pricing_min is None or float(c.public_pricing_min) > budget_max:
                continue
        if min_experience is not None:
            if c.years_experience is None or c.years_experience < min_experience:
                continue
        filtered.append(c)

    weights = load_company_weights(db)
    scored = [
        _to_summary(
            c,
            weights,
            target_technology=technology,
            target_category=category,
            target_country=country,
            target_city=city,
        )
        for c in filtered
    ]
    # Rank by explainable overall_score (never by lowest price!)
    scored.sort(key=lambda x: x.overall_score, reverse=True)

    total = len(scored)
    start = (page - 1) * page_size
    items = scored[start : start + page_size]
    return CompanyListResponse(items=items, total=total, page=page, page_size=page_size)


@router.post("/compare", response_model=List[CompanyDetailResponse])
def compare_companies(
    payload: CompanyCompareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[CompanyDetailResponse]:
    companies = db.scalars(
        select(Company)
        .options(
            selectinload(Company.services),
            selectinload(Company.locations),
            selectinload(Company.portfolio),
            selectinload(Company.reviews),
            selectinload(Company.certifications),
        )
        .where(Company.id.in_(payload.company_ids))
    ).all()
    if len(companies) < 2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="At least 2 matching companies are required for comparison",
        )

    weights = load_company_weights(db)
    results: List[CompanyDetailResponse] = []
    for c in companies:
        summary = _to_summary(
            c,
            weights,
            target_technology=payload.target_technology,
            target_category=payload.target_category,
            target_country=payload.target_country,
            target_city=payload.target_city,
        )
        results.append(
            CompanyDetailResponse(
                **summary.model_dump(),
                headquarters=c.headquarters,
                public_partnerships=c.public_partnerships,
                public_client_references=c.public_client_references,
                public_pricing_note=c.public_pricing_note,
                public_contact_email=c.public_contact_email,
                public_contact_phone=c.public_contact_phone,
                source_urls=c.source_urls,
                field_provenance=c.field_provenance,
                services=[CompanyServiceResponse.model_validate(s) for s in c.services],
                portfolio=[CompanyPortfolioResponse.model_validate(p) for p in c.portfolio],
                reviews=[CompanyReviewResponse.model_validate(r) for r in c.reviews],
                certifications=[
                    CompanyCertificationResponse.model_validate(cert) for cert in c.certifications
                ],
                updated_at=c.updated_at,
            )
        )
    return results


@router.get("/{company_id}", response_model=CompanyDetailResponse)
def get_company_profile(
    company_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyDetailResponse:
    c = db.scalar(
        select(Company)
        .options(
            selectinload(Company.services),
            selectinload(Company.locations),
            selectinload(Company.portfolio),
            selectinload(Company.reviews),
            selectinload(Company.certifications),
        )
        .where(Company.id == company_id)
    )
    if c is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")

    weights = load_company_weights(db)
    summary = _to_summary(c, weights)
    return CompanyDetailResponse(
        **summary.model_dump(),
        headquarters=c.headquarters,
        public_partnerships=c.public_partnerships,
        public_client_references=c.public_client_references,
        public_pricing_note=c.public_pricing_note,
        public_contact_email=c.public_contact_email,
        public_contact_phone=c.public_contact_phone,
        source_urls=c.source_urls,
        field_provenance=c.field_provenance,
        services=[CompanyServiceResponse.model_validate(s) for s in c.services],
        portfolio=[CompanyPortfolioResponse.model_validate(p) for p in c.portfolio],
        reviews=[CompanyReviewResponse.model_validate(r) for r in c.reviews],
        certifications=[
            CompanyCertificationResponse.model_validate(cert) for cert in c.certifications
        ],
        updated_at=c.updated_at,
    )
