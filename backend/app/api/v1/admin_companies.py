from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.company import Company, CompanyVerification
from app.models.pricing_data import ImportBatch
from app.models.user import User, UserRole
from app.schemas.company import CompanyCreateRequest, CompanyDetailResponse, CompanyVerifyRequest
from app.schemas.pricing_data import ImportBatchResponse
from app.services.audit import record_audit_log
from app.services.company_csv_import import (
    _slugify,
    process_company_csv_import,
    rollback_company_import_batch,
)
from app.api.v1.companies import _to_summary
from app.schemas.company import (
    CompanyCertificationResponse,
    CompanyPortfolioResponse,
    CompanyReviewResponse,
    CompanyServiceResponse,
)
from app.services.company_scoring import load_company_weights

router = APIRouter(prefix="/admin/companies", tags=["admin-companies"])
ADMIN_GUARD = require_roles(UserRole.OWNER, UserRole.ADMIN)


@router.post("", response_model=CompanyDetailResponse, status_code=status.HTTP_201_CREATED)
def create_company_record(
    payload: CompanyCreateRequest,
    request: Request,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> CompanyDetailResponse:
    c = Company(
        name=payload.name.strip(),
        slug=_slugify(payload.name),
        official_website=payload.official_website,
        headquarters=f"{payload.city}, {payload.country}" if payload.city else payload.country,
        country=payload.country,
        city=payload.city,
        company_category=payload.company_category,
        industry_focus=payload.industry_focus,
        technology_specialization=payload.technology_specialization,
        public_team_size=payload.public_team_size,
        years_experience=payload.years_experience,
        delivery_model=payload.delivery_model,
        support_model=payload.support_model,
        source_urls=[payload.source_url],
        field_provenance={
            "profile": {
                "status": payload.provenance_status,
                "source_url": payload.source_url,
                "retrieved_at": str(payload.retrieved_at),
            }
        },
        verification_status=payload.provenance_status,
        last_verified_at=payload.retrieved_at if payload.provenance_status == "verified" else None,
        is_demo=payload.is_demo,
    )
    db.add(c)
    db.flush()
    record_audit_log(
        db,
        action="admin.company_create",
        resource_type="company",
        resource_id=str(c.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"name": c.name, "verification_status": c.verification_status},
        request=request,
    )
    db.commit()
    c = db.scalar(
        select(Company)
        .options(
            selectinload(Company.services),
            selectinload(Company.locations),
            selectinload(Company.portfolio),
            selectinload(Company.reviews),
            selectinload(Company.certifications),
        )
        .where(Company.id == c.id)
    )
    assert c is not None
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
        services=[],
        portfolio=[],
        reviews=[],
        certifications=[],
        updated_at=c.updated_at,
    )


@router.patch("/{company_id}/verify", response_model=dict)
def verify_company(
    company_id: UUID,
    payload: CompanyVerifyRequest,
    request: Request,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> dict:
    c = db.get(Company, company_id)
    if c is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")

    c.verification_status = payload.verification_status
    if payload.verification_status == "verified":
        c.last_verified_at = datetime.now(timezone.utc).date()

    ver = CompanyVerification(
        company_id=c.id,
        verification_status=payload.verification_status,
        verified_by_user_id=current_user.id,
        evidence_url=payload.evidence_url,
        notes=payload.notes,
    )
    db.add(ver)
    record_audit_log(
        db,
        action="admin.company_verify",
        resource_type="company",
        resource_id=str(c.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"verification_status": payload.verification_status},
        request=request,
    )
    db.commit()
    return {"id": str(c.id), "verification_status": c.verification_status}


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company(
    company_id: UUID,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> None:
    c = db.get(Company, company_id)
    if c is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
    db.delete(c)
    db.commit()


@router.post("/imports/csv", response_model=ImportBatchResponse)
async def import_companies_csv(
    template_type: str = Form(...),
    dry_run: bool = Form(False),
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
    try:
        batch = process_company_csv_import(
            db,
            template_type=template_type,
            filename=file.filename,
            raw_bytes=raw_bytes,
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            dry_run=dry_run,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return ImportBatchResponse.model_validate(batch)


@router.post("/imports/{batch_id}/rollback", response_model=ImportBatchResponse)
def rollback_company_batch(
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
        updated = rollback_company_import_batch(db, batch=batch, user_id=current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return ImportBatchResponse.model_validate(updated)
