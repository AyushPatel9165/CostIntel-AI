from pathlib import Path
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.rate_limit import upload_limiter
from app.models.costing import CostEstimate
from app.models.project import Project
from app.models.quotation import (
    Quotation,
    QuotationLineItem,
    RiskFinding,
    UploadedDocument,
)
from app.models.user import User, UserRole
from app.schemas.quotation import (
    QuotationCompareRequest,
    QuotationResponse,
    QuotationUpdateRequest,
    RiskFindingResponse,
)
from app.services.audit import record_audit_log
from app.services.quotation_comparison import (
    CurrencyMismatchError,
    compare_quotation_against_estimate,
)
from app.services.quotation_extractor import extract_quotation_fields
from app.services.quotation_storage import (
    PRIVATE_UPLOAD_ROOT,
    FileValidationError,
    validate_and_store_upload,
)

router = APIRouter(tags=["quotations"])
WRITE_GUARD = require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)


def _get_org_project(db: Session, project_id: UUID, org_id: UUID) -> Project:
    proj = db.scalar(
        select(Project).where(Project.id == project_id, Project.organization_id == org_id)
    )
    if proj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return proj


def _get_org_quotation(db: Session, quotation_id: UUID, org_id: UUID) -> Quotation:
    q = db.scalar(
        select(Quotation)
        .options(selectinload(Quotation.line_items), selectinload(Quotation.findings))
        .where(Quotation.id == quotation_id, Quotation.organization_id == org_id)
    )
    if q is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found")
    return q


@router.post(
    "/projects/{project_id}/quotations/upload",
    response_model=QuotationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_quotation(
    project_id: UUID,
    request: Request,
    use_llm: bool = Form(False),
    llm_consent: bool = Form(False),
    file: UploadFile = File(...),
    current_user: User = Depends(WRITE_GUARD),
    db: Session = Depends(get_db),
) -> QuotationResponse:
    upload_limiter.check(str(current_user.id))
    project = _get_org_project(db, project_id, current_user.organization_id)
    raw_bytes = await file.read()

    try:
        stored = validate_and_store_upload(
            organization_id=current_user.organization_id,
            original_filename=file.filename or "",
            raw_bytes=raw_bytes,
        )
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc

    doc = UploadedDocument(
        organization_id=current_user.organization_id,
        project_id=project.id,
        uploaded_by_user_id=current_user.id,
        original_filename=file.filename or stored.stored_filename,
        stored_filename=stored.stored_filename,
        storage_path=stored.storage_path,
        mime_type=stored.mime_type,
        file_type=stored.file_type,
        file_size_bytes=stored.file_size_bytes,
        sha256_hash=stored.sha256_hash,
        extracted_text=stored.extracted_text,
        ocr_status=stored.ocr_status,
    )
    db.add(doc)
    db.flush()

    extracted, used_provider = extract_quotation_fields(
        text=stored.extracted_text,
        use_llm=use_llm,
        llm_consent=llm_consent,
    )

    q = Quotation(
        organization_id=current_user.organization_id,
        project_id=project.id,
        document_id=doc.id,
        created_by_user_id=current_user.id,
        vendor_name=extracted.vendor_name,
        quoted_amount=extracted.quoted_amount,
        currency=extracted.currency,
        scope_summary=extracted.scope_summary,
        modules=extracted.modules,
        timeline_weeks=extracted.timeline_weeks,
        timeline_text=extracted.timeline_text,
        team_composition=extracted.team_composition,
        technology_stack=extracted.technology_stack,
        infrastructure=extracted.infrastructure,
        maintenance_terms=extracted.maintenance_terms,
        payment_terms=extracted.payment_terms,
        exclusions=extracted.exclusions,
        warranty=extracted.warranty,
        support_terms=extracted.support_terms,
        recurring_charges=extracted.recurring_charges,
        recurring_charges_note=extracted.recurring_charges_note,
        extraction_provider=used_provider,
        llm_consent_given=bool(use_llm and llm_consent),
        status="extracted",
    )
    db.add(q)
    db.flush()

    for li in extracted.line_items:
        db.add(
            QuotationLineItem(
                quotation_id=q.id,
                title=li.title,
                category=li.category,
                amount=li.amount,
                currency=li.currency,
                is_recurring=li.is_recurring,
                notes=li.notes,
            )
        )

    record_audit_log(
        db,
        action="quotation.upload",
        resource_type="quotation",
        resource_id=str(q.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={
            "file_type": stored.file_type,
            "sha256": stored.sha256_hash,
            "ocr_status": stored.ocr_status,
            "provider": used_provider,
        },
        request=request,
    )
    db.commit()
    q = _get_org_quotation(db, q.id, current_user.organization_id)
    res = QuotationResponse.model_validate(q)
    res.ocr_status = doc.ocr_status
    return res


@router.post(
    "/projects/{project_id}/quotations/manual",
    response_model=QuotationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_manual_quotation(
    project_id: UUID,
    payload: QuotationUpdateRequest,
    request: Request,
    current_user: User = Depends(WRITE_GUARD),
    db: Session = Depends(get_db),
) -> QuotationResponse:
    upload_limiter.check(str(current_user.id))
    project = _get_org_project(db, project_id, current_user.organization_id)
    q = Quotation(
        organization_id=current_user.organization_id,
        project_id=project.id,
        created_by_user_id=current_user.id,
        vendor_name=payload.vendor_name or "not found",
        quoted_amount=payload.quoted_amount,
        currency=payload.currency or "not found",
        scope_summary=payload.scope_summary or "not found",
        modules=payload.modules or [],
        timeline_weeks=payload.timeline_weeks,
        timeline_text=payload.timeline_text or "not found",
        team_composition=payload.team_composition or "not found",
        technology_stack=payload.technology_stack or [],
        infrastructure=payload.infrastructure or "not found",
        maintenance_terms=payload.maintenance_terms or "not found",
        payment_terms=payload.payment_terms or "not found",
        exclusions=payload.exclusions or [],
        warranty=payload.warranty or "not found",
        support_terms=payload.support_terms or "not found",
        recurring_charges=payload.recurring_charges,
        recurring_charges_note=payload.recurring_charges_note or "not found",
        extraction_provider="manual",
        llm_consent_given=False,
        status="extracted",
    )
    db.add(q)
    db.flush()
    for li in payload.line_items or []:
        db.add(QuotationLineItem(quotation_id=q.id, **li.model_dump()))
    record_audit_log(
        db,
        action="quotation.manual_create",
        resource_type="quotation",
        resource_id=str(q.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    return QuotationResponse.model_validate(_get_org_quotation(db, q.id, current_user.organization_id))


@router.get("/projects/{project_id}/quotations", response_model=List[QuotationResponse])
def list_project_quotations(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[QuotationResponse]:
    _get_org_project(db, project_id, current_user.organization_id)
    rows = db.scalars(
        select(Quotation)
        .options(selectinload(Quotation.line_items), selectinload(Quotation.findings))
        .where(
            Quotation.project_id == project_id,
            Quotation.organization_id == current_user.organization_id,
        )
        .order_by(Quotation.created_at.desc())
    ).all()
    return [QuotationResponse.model_validate(q) for q in rows]


@router.get("/quotations/{quotation_id}", response_model=QuotationResponse)
def get_quotation(
    quotation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotationResponse:
    q = _get_org_quotation(db, quotation_id, current_user.organization_id)
    res = QuotationResponse.model_validate(q)
    if q.document_id:
        doc = db.get(UploadedDocument, q.document_id)
        if doc:
            res.ocr_status = doc.ocr_status
    return res


@router.put("/quotations/{quotation_id}", response_model=QuotationResponse)
def update_quotation(
    quotation_id: UUID,
    payload: QuotationUpdateRequest,
    current_user: User = Depends(WRITE_GUARD),
    db: Session = Depends(get_db),
) -> QuotationResponse:
    q = _get_org_quotation(db, quotation_id, current_user.organization_id)
    updates = payload.model_dump(exclude_unset=True, exclude={"line_items"})
    for field, val in updates.items():
        setattr(q, field, val)

    if payload.line_items is not None:
        db.execute(delete(QuotationLineItem).where(QuotationLineItem.quotation_id == q.id))
        for li in payload.line_items:
            db.add(QuotationLineItem(quotation_id=q.id, **li.model_dump()))

    db.commit()
    return QuotationResponse.model_validate(_get_org_quotation(db, q.id, current_user.organization_id))


@router.post("/quotations/{quotation_id}/compare", response_model=QuotationResponse)
def compare_quotation(
    quotation_id: UUID,
    payload: QuotationCompareRequest,
    request: Request,
    current_user: User = Depends(WRITE_GUARD),
    db: Session = Depends(get_db),
) -> QuotationResponse:
    q = _get_org_quotation(db, quotation_id, current_user.organization_id)

    if payload.estimate_id is not None:
        est = db.scalar(
            select(CostEstimate).where(
                CostEstimate.id == payload.estimate_id,
                CostEstimate.organization_id == current_user.organization_id,
            )
        )
    else:
        est = db.scalar(
            select(CostEstimate)
            .where(
                CostEstimate.project_id == q.project_id,
                CostEstimate.organization_id == current_user.organization_id,
            )
            .order_by(CostEstimate.created_at.desc())
            .limit(1)
        )

    if est is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="An independent CostEstimate must be calculated before comparing a quotation.",
        )

    try:
        compare_quotation_against_estimate(db, quotation=q, estimate=est)
    except CurrencyMismatchError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc

    record_audit_log(
        db,
        action="quotation.compare",
        resource_type="quotation",
        resource_id=str(q.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"estimate_id": str(est.id)},
        request=request,
    )
    db.commit()
    return QuotationResponse.model_validate(_get_org_quotation(db, q.id, current_user.organization_id))


@router.get("/projects/{project_id}/risks", response_model=List[RiskFindingResponse])
def list_project_risks(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[RiskFindingResponse]:
    _get_org_project(db, project_id, current_user.organization_id)
    rows = db.scalars(
        select(RiskFinding)
        .where(
            RiskFinding.project_id == project_id,
            RiskFinding.organization_id == current_user.organization_id,
        )
        .order_by(RiskFinding.created_at.desc())
    ).all()
    return [RiskFindingResponse.model_validate(r) for r in rows]


@router.get("/documents/{document_id}/download")
def download_private_document(
    document_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    doc = db.scalar(
        select(UploadedDocument).where(
            UploadedDocument.id == document_id,
            UploadedDocument.organization_id == current_user.organization_id,
        )
    )
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    file_path = Path(doc.storage_path).resolve()
    if not file_path.is_relative_to(PRIVATE_UPLOAD_ROOT.resolve()) or not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    record_audit_log(
        db,
        action="document.download",
        resource_type="uploaded_document",
        resource_id=str(doc.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        request=request,
    )
    db.commit()
    return FileResponse(path=str(file_path), media_type=doc.mime_type, filename=doc.original_filename)
