from datetime import date
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.costing.salary_converter import convert_salary_to_productive_hourly_rate
from app.models.costing import DeveloperRole, EstimationConfig, PricingSource, RateType, RegionalRate
from app.models.pricing_data import DatasetInventory, ExchangeRate, ImportBatch, VendorQuoteRateStaging
from app.models.quotation import Quotation
from app.models.user import User, UserRole
from app.schemas.pricing_data import (
    DatasetInventoryCreate,
    DatasetInventoryResponse,
    ExchangeRateCreate,
    ExchangeRateResponse,
    ImportBatchResponse,
    PricingSourceCreate,
    PricingSourceResponse,
    RegionalRateCreate,
    RegionalRateResponse,
)
from app.services.audit import record_audit_log
from app.services.collector_runner import get_collector_statuses, run_collector
from app.services.csv_import import process_csv_import, rollback_import_batch
from app.services.data_refresh import (
    get_refresh_status,
    refresh_cloud_pricing,
    refresh_ecb_exchange_rates,
)
from app.services.vendor_quote_rates import (
    extract_staging_rates_from_quotation,
    import_vendor_quote_rates_csv,
    review_and_publish_staging_rates,
)

router = APIRouter(prefix="/admin", tags=["admin-pricing"])

ADMIN_GUARD = require_roles(UserRole.OWNER, UserRole.ADMIN)


@router.get("/pricing-sources", response_model=List[PricingSourceResponse])
def list_pricing_sources(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> List[PricingSourceResponse]:
    rows = db.scalars(select(PricingSource).order_by(PricingSource.updated_at.desc())).all()
    return [PricingSourceResponse.model_validate(r) for r in rows]


@router.post(
    "/pricing-sources",
    response_model=PricingSourceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_pricing_source(
    payload: PricingSourceCreate,
    request: Request,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> PricingSourceResponse:
    existing = db.scalar(select(PricingSource).where(PricingSource.name == payload.name))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Pricing source with this name already exists",
        )
    src = PricingSource(**payload.model_dump())
    db.add(src)
    db.flush()
    record_audit_log(
        db,
        action="admin.pricing_source_create",
        resource_type="pricing_source",
        resource_id=str(src.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"name": src.name, "verification_status": src.verification_status},
        request=request,
    )
    db.commit()
    db.refresh(src)
    return PricingSourceResponse.model_validate(src)


@router.delete("/pricing-sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pricing_source(
    source_id: UUID,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> None:
    src = db.get(PricingSource, source_id)
    if src is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pricing source not found")
    in_use = db.scalar(select(RegionalRate.id).where(RegionalRate.source_id == source_id).limit(1))
    if in_use is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete pricing source referenced by regional rates",
        )
    db.delete(src)
    db.commit()


@router.get("/rates", response_model=List[RegionalRateResponse])
def list_admin_rates(
    region: Optional[str] = None,
    rate_type: Optional[str] = None,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> List[RegionalRateResponse]:
    stmt = (
        select(RegionalRate, DeveloperRole, PricingSource)
        .join(DeveloperRole, RegionalRate.role_id == DeveloperRole.id)
        .join(PricingSource, RegionalRate.source_id == PricingSource.id)
    )
    if region:
        stmt = stmt.where(RegionalRate.region == region)
    if rate_type:
        stmt = stmt.where(RegionalRate.rate_type == RateType(rate_type.lower()))
    stmt = stmt.order_by(RegionalRate.updated_at.desc()).limit(200)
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


@router.post("/rates", response_model=RegionalRateResponse, status_code=status.HTTP_201_CREATED)
def create_admin_rate(
    payload: RegionalRateCreate,
    request: Request,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> RegionalRateResponse:
    role = db.scalar(select(DeveloperRole).where(DeveloperRole.code == payload.role_code))
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Developer role not found")

    src = db.get(PricingSource, payload.source_id)
    if src is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pricing source not found")

    # Enforce strict separation between employee annual salary and agency/freelancer hourly rates
    if payload.rate_type == "employee":
        if payload.unit != "annual" or payload.annual_salary is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Employee rates must specify unit='annual' and annual_salary",
            )
        cfg_rows = {
            r.config_key: r.value
            for r in db.scalars(select(EstimationConfig).where(EstimationConfig.is_active.is_(True))).all()
        }
        conv = convert_salary_to_productive_hourly_rate(
            annual_salary=payload.annual_salary,
            benefits_multiplier=cfg_rows.get("salary_benefits_multiplier", 1.20),
            overhead_multiplier=cfg_rows.get("salary_overhead_multiplier", 1.15),
            utilization_rate=cfg_rows.get("salary_utilization_rate", 0.75),
            annual_working_hours=cfg_rows.get("salary_annual_working_hours", 1920),
        )
        hourly = conv.productive_hourly_rate
    else:
        if payload.unit != "hourly" or payload.hourly_rate is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Non-employee rates must specify unit='hourly' and hourly_rate",
            )
        hourly = payload.hourly_rate

    rr = RegionalRate(
        role_id=role.id,
        source_id=src.id,
        region=payload.region,
        city=payload.city,
        rate_type=RateType(payload.rate_type),
        currency=payload.currency,
        unit=payload.unit,
        hourly_rate=hourly,
        annual_salary=payload.annual_salary,
        collection_date=payload.collection_date,
        effective_date=payload.effective_date,
        expires_at=payload.expires_at,
        verification_status=payload.verification_status,
        is_demo=payload.is_demo,
    )
    db.add(rr)
    db.flush()
    record_audit_log(
        db,
        action="admin.rate_create",
        resource_type="regional_rate",
        resource_id=str(rr.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"role": role.code, "region": rr.region, "city": rr.city, "currency": rr.currency},
        request=request,
    )
    db.commit()
    db.refresh(rr)
    return RegionalRateResponse(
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


@router.delete("/rates/{rate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_rate(
    rate_id: UUID,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> None:
    rr = db.get(RegionalRate, rate_id)
    if rr is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rate not found")
    db.delete(rr)
    db.commit()


@router.get("/exchange-rates", response_model=List[ExchangeRateResponse])
def list_exchange_rates(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> List[ExchangeRateResponse]:
    rows = db.scalars(select(ExchangeRate).order_by(ExchangeRate.rate_timestamp.desc())).all()
    return [ExchangeRateResponse.model_validate(r) for r in rows]


@router.post(
    "/exchange-rates",
    response_model=ExchangeRateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_exchange_rate(
    payload: ExchangeRateCreate,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> ExchangeRateResponse:
    fx = ExchangeRate(**payload.model_dump())
    db.add(fx)
    db.commit()
    db.refresh(fx)
    return ExchangeRateResponse.model_validate(fx)


@router.delete("/exchange-rates/{rate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_exchange_rate(
    rate_id: UUID,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> None:
    fx = db.get(ExchangeRate, rate_id)
    if fx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exchange rate not found")
    db.delete(fx)
    db.commit()


@router.get("/datasets", response_model=List[DatasetInventoryResponse])
def list_datasets(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> List[DatasetInventoryResponse]:
    rows = db.scalars(
        select(DatasetInventory).order_by(DatasetInventory.collection_date.desc())
    ).all()
    return [DatasetInventoryResponse.model_validate(r) for r in rows]


@router.post(
    "/datasets",
    response_model=DatasetInventoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_dataset(
    payload: DatasetInventoryCreate,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> DatasetInventoryResponse:
    existing = db.scalar(select(DatasetInventory).where(DatasetInventory.name == payload.name))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Dataset already exists")
    ds = DatasetInventory(**payload.model_dump())
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return DatasetInventoryResponse.model_validate(ds)


@router.post("/imports/csv", response_model=ImportBatchResponse)
async def upload_csv_import(
    template_type: str = Form(...),
    dry_run: bool = Form(False),
    expected_currency: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> ImportBatchResponse:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Only .csv files are supported",
        )
    raw_bytes = await file.read()
    if len(raw_bytes) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="CSV file exceeds 5 MB limit",
        )
    try:
        batch = process_csv_import(
            db,
            template_type=template_type,
            filename=file.filename,
            raw_bytes=raw_bytes,
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            dry_run=dry_run,
            expected_currency=expected_currency,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return ImportBatchResponse.model_validate(batch)


@router.get("/imports", response_model=List[ImportBatchResponse])
def list_import_batches(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> List[ImportBatchResponse]:
    rows = db.scalars(
        select(ImportBatch)
        .where(ImportBatch.organization_id == current_user.organization_id)
        .order_by(ImportBatch.created_at.desc())
        .limit(50)
    ).all()
    return [ImportBatchResponse.model_validate(r) for r in rows]


@router.post("/imports/{batch_id}/rollback", response_model=ImportBatchResponse)
def rollback_batch(
    batch_id: UUID,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> ImportBatchResponse:
    batch = db.scalar(
        select(ImportBatch).where(
            ImportBatch.id == batch_id,
            ImportBatch.organization_id == current_user.organization_id,
        )
    )
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import batch not found")
    try:
        updated = rollback_import_batch(db, batch=batch, user_id=current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return ImportBatchResponse.model_validate(updated)


class VendorQuoteReviewRequest(BaseModel):
    staging_ids: List[UUID]
    action: str
    dry_run: bool = False


class VendorQuoteExtractRequest(BaseModel):
    region: str = "India"
    city: Optional[str] = None
    rate_type: str = "agency"
    consent_flag: bool = False


@router.get("/vendor-quote-staging", response_model=List[dict])
def list_vendor_quote_staging(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> List[dict]:
    rows = db.scalars(
        select(VendorQuoteRateStaging)
        .where(VendorQuoteRateStaging.organization_id == current_user.organization_id)
        .order_by(VendorQuoteRateStaging.created_at.desc())
        .limit(200)
    ).all()
    return [
        {
            "id": str(r.id),
            "quote_reference": r.quote_reference,
            "vendor_fingerprint": r.vendor_fingerprint,
            "role_code": r.role_code,
            "region": r.region,
            "city": r.city,
            "rate_type": r.rate_type,
            "currency": r.currency,
            "hourly_rate": float(r.hourly_rate),
            "collection_date": str(r.collection_date),
            "consent_flag": r.consent_flag,
            "review_status": r.review_status,
        }
        for r in rows
    ]


@router.post("/vendor-quote-staging/extract/{quotation_id}", response_model=dict)
def extract_vendor_quote_to_staging(
    quotation_id: UUID,
    payload: VendorQuoteExtractRequest,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    quotation = db.scalar(
        select(Quotation).where(
            Quotation.id == quotation_id,
            Quotation.organization_id == current_user.organization_id,
        )
    )
    if quotation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found")
    try:
        rows = extract_staging_rates_from_quotation(
            db,
            quotation=quotation,
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            region=payload.region,
            city=payload.city,
            rate_type=payload.rate_type,
            consent_flag=payload.consent_flag,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return {"staged_count": len(rows), "staging_ids": [str(r.id) for r in rows]}


@router.post("/vendor-quote-staging/import-csv", response_model=dict)
async def import_vendor_quote_csv(
    dry_run: bool = Form(default=True),
    file: UploadFile = File(...),
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Only .csv files are supported",
        )
    raw = await file.read()
    return import_vendor_quote_rates_csv(
        db,
        raw_bytes=raw,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        dry_run=dry_run,
    )


@router.post("/vendor-quote-staging/review", response_model=dict)
def review_vendor_quote_staging(
    payload: VendorQuoteReviewRequest,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return review_and_publish_staging_rates(
            db,
            staging_ids=payload.staging_ids,
            action=payload.action,
            organization_id=current_user.organization_id,
            admin_user_id=current_user.id,
            dry_run=payload.dry_run,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.get("/refresh-status", response_model=dict)
def read_refresh_status(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    return get_refresh_status(db)


@router.post("/refresh/exchange-rates", response_model=dict)
def trigger_ecb_refresh(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    return refresh_ecb_exchange_rates(db)


@router.post("/refresh/cloud-pricing", response_model=dict)
def trigger_cloud_refresh(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    return refresh_cloud_pricing(db)


@router.get("/collectors/status", response_model=dict)
def read_collectors_status(
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    return {"collectors": get_collector_statuses(db)}


@router.post("/collectors/run", response_model=dict)
def run_collector_endpoint(
    request: Request,
    payload: dict,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    collector = str(payload.get("collector") or "").strip()
    dry_run = bool(payload.get("dry_run", True))
    try:
        return run_collector(
            db,
            collector_name=collector,
            dry_run=dry_run,
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
