from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.costing import DeveloperRole, PricingSource, RateType, RegionalRate
from app.models.pricing_data import DatasetInventory, ExchangeRate, LlmApiPricing
from app.models.user import User
from app.schemas.pricing_data import (
    DatasetInventoryResponse,
    ExchangeRateResponse,
    PricingSourceResponse,
    RegionalRateResponse,
)

router = APIRouter(prefix="/benchmarks", tags=["benchmarks"])


@router.get("/roles", response_model=List[dict])
def list_roles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[dict]:
    roles = db.scalars(
        select(DeveloperRole).where(DeveloperRole.is_active.is_(True)).order_by(DeveloperRole.name)
    ).all()
    return [{"code": r.code, "name": r.name, "category": r.category} for r in roles]


@router.get("/rates", response_model=List[RegionalRateResponse])
def explore_benchmark_rates(
    region: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    role_code: Optional[str] = Query(default=None),
    rate_type: Optional[str] = Query(default=None),
    currency: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    include_demo: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[RegionalRateResponse]:
    stmt = (
        select(RegionalRate, DeveloperRole, PricingSource)
        .join(DeveloperRole, RegionalRate.role_id == DeveloperRole.id)
        .join(PricingSource, RegionalRate.source_id == PricingSource.id)
    )
    if region:
        stmt = stmt.where(RegionalRate.region == region)
    if city:
        stmt = stmt.where(RegionalRate.city == city)
    if role_code:
        stmt = stmt.where(DeveloperRole.code == role_code)
    if rate_type:
        stmt = stmt.where(RegionalRate.rate_type == RateType(rate_type.lower()))
    if currency:
        stmt = stmt.where(RegionalRate.currency == currency.upper())
    if verification_status:
        stmt = stmt.where(RegionalRate.verification_status == verification_status.lower())
    if not include_demo:
        stmt = stmt.where(RegionalRate.is_demo.is_(False))

    stmt = stmt.order_by(RegionalRate.region, RegionalRate.city, DeveloperRole.name).limit(300)
    rows = db.execute(stmt).all()
    return [
        RegionalRateResponse(
            id=rr.id,
            role_id=rr.role_id,
            role_code=role.code,
            role_name=role.name,
            source_id=rr.source_id,
            source_name=src.name,
            source_url=src.source_url,
            region=rr.region,
            city=rr.city,
            rate_type=rr.rate_type.value,
            currency=rr.currency,
            unit=rr.unit,
            hourly_rate=rr.hourly_rate,
            annual_salary=rr.annual_salary,
            collection_date=rr.collection_date,
            effective_date=rr.effective_date,
            expires_at=rr.expires_at,
            verification_status=rr.verification_status,
            is_demo=rr.is_demo,
            updated_at=rr.updated_at,
        )
        for rr, role, src in rows
    ]


@router.get("/sources", response_model=List[PricingSourceResponse])
def explore_sources(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[PricingSourceResponse]:
    rows = db.scalars(select(PricingSource).order_by(PricingSource.updated_at.desc())).all()
    return [PricingSourceResponse.model_validate(r) for r in rows]


@router.get("/datasets", response_model=List[DatasetInventoryResponse])
def explore_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[DatasetInventoryResponse]:
    rows = db.scalars(
        select(DatasetInventory).order_by(DatasetInventory.collection_date.desc())
    ).all()
    return [DatasetInventoryResponse.model_validate(r) for r in rows]


@router.get("/exchange-rates", response_model=List[ExchangeRateResponse])
def explore_exchange_rates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ExchangeRateResponse]:
    rows = db.scalars(select(ExchangeRate).order_by(ExchangeRate.rate_timestamp.desc())).all()
    return [ExchangeRateResponse.model_validate(r) for r in rows]


@router.get("/llm-pricing", response_model=List[dict])
def explore_llm_pricing(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[dict]:
    rows = db.scalars(
        select(LlmApiPricing).order_by(LlmApiPricing.provider, LlmApiPricing.model_name)
    ).all()
    return [
        {
            "id": str(r.id),
            "provider": r.provider,
            "model_name": r.model_name,
            "input_price_per_1m_tokens": float(r.input_price_per_1m_tokens),
            "output_price_per_1m_tokens": float(r.output_price_per_1m_tokens),
            "currency": r.currency,
            "source_name": r.source_name,
            "source_url": r.source_url,
            "collection_date": str(r.collection_date),
            "verification_status": r.verification_status,
            "is_demo": r.is_demo,
        }
        for r in rows
    ]
