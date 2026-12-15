from collections import defaultdict
from datetime import date
from typing import Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.audit_log import AuditLog
from app.models.company import Company, CompanyVerification
from app.models.costing import PricingSource, RegionalRate
from app.models.knowledge import KnowledgeDocument
from app.models.pricing_data import DatasetInventory, ExchangeRate
from app.models.user import User, UserRole
from app.schemas.admin import (
    AdminCounts,
    AdminOverviewResponse,
    FreshnessItem,
    MlModelsStatus,
    VerificationSummaryBucket,
)

router = APIRouter(prefix="/admin", tags=["admin"])


def _freshness_label(age_days: int) -> str:
    if age_days <= 30:
        return "fresh"
    if age_days <= 90:
        return "aging"
    return "stale"


@router.get("/overview", response_model=AdminOverviewResponse)
def get_admin_overview(
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AdminOverviewResponse:
    """Admin overview: org user/audit counts, data freshness, source verification, and honest ML status."""
    today = date.today()
    org_id = current_user.organization_id

    counts = AdminCounts(
        org_users=int(
            db.scalar(select(func.count(User.id)).where(User.organization_id == org_id)) or 0
        ),
        org_audit_logs=int(
            db.scalar(select(func.count(AuditLog.id)).where(AuditLog.organization_id == org_id))
            or 0
        ),
        pricing_sources=int(db.scalar(select(func.count(PricingSource.id))) or 0),
        regional_rates=int(db.scalar(select(func.count(RegionalRate.id))) or 0),
        companies=int(db.scalar(select(func.count(Company.id))) or 0),
        datasets=int(db.scalar(select(func.count(DatasetInventory.id))) or 0),
        knowledge_documents=int(db.scalar(select(func.count(KnowledgeDocument.id))) or 0),
    )

    freshness: List[FreshnessItem] = []

    pricing_sources = db.scalars(select(PricingSource).order_by(PricingSource.collection_date.desc())).all()
    pricing_status_counts: Dict[str, int] = defaultdict(int)
    for src in pricing_sources:
        pricing_status_counts[src.verification_status] += 1
        age = max(0, (today - src.collection_date).days)
        freshness.append(
            FreshnessItem(
                category="pricing_source",
                name=src.name,
                verification_status=src.verification_status,
                is_demo=src.is_demo,
                last_updated=src.collection_date,
                age_days=age,
                freshness_status=_freshness_label(age),
                source_url=src.source_url,
            )
        )

    datasets = db.scalars(select(DatasetInventory).order_by(DatasetInventory.collection_date.desc())).all()
    for ds in datasets:
        age = max(0, (today - ds.collection_date).days)
        freshness.append(
            FreshnessItem(
                category="dataset",
                name=ds.name,
                verification_status=ds.data_quality_status,
                is_demo=ds.is_demo,
                last_updated=ds.collection_date,
                age_days=age,
                freshness_status=_freshness_label(age),
                source_url=ds.source_url,
            )
        )

    fx_latest = db.scalars(select(ExchangeRate).order_by(ExchangeRate.rate_timestamp.desc()).limit(10)).all()
    for fx in fx_latest:
        fx_date = fx.rate_timestamp.date()
        age = max(0, (today - fx_date).days)
        freshness.append(
            FreshnessItem(
                category="exchange_rate",
                name=f"{fx.base_currency} -> {fx.target_currency} ({fx.source_name})",
                verification_status="demo" if fx.is_demo else "verified",
                is_demo=fx.is_demo,
                last_updated=fx_date,
                age_days=age,
                freshness_status=_freshness_label(age),
                source_url=fx.source_url,
            )
        )

    k_docs = db.scalars(
        select(KnowledgeDocument).order_by(KnowledgeDocument.retrieved_at.desc()).limit(20)
    ).all()
    knowledge_status_counts: Dict[str, int] = defaultdict(int)
    for kd in k_docs:
        knowledge_status_counts[kd.verification_status] += 1
        age = max(0, (today - kd.retrieved_at).days)
        freshness.append(
            FreshnessItem(
                category="knowledge_document",
                name=kd.title,
                verification_status=kd.verification_status,
                is_demo=kd.is_demo,
                last_updated=kd.retrieved_at,
                age_days=age,
                freshness_status=_freshness_label(age),
                source_url=kd.source_url,
            )
        )

    company_verifs = db.scalars(select(CompanyVerification)).all()
    company_status_counts: Dict[str, int] = defaultdict(int)
    for cv in company_verifs:
        company_status_counts[cv.verification_status] += 1

    verification_summary = [
        VerificationSummaryBucket(domain="pricing_sources", counts=dict(pricing_status_counts)),
        VerificationSummaryBucket(domain="companies", counts=dict(company_status_counts)),
        VerificationSummaryBucket(domain="knowledge_documents", counts=dict(knowledge_status_counts)),
    ]

    ml_status = MlModelsStatus(
        status="not_trained",
        message=(
            "No ML models trained — insufficient validated historical project cost data "
            "(Phase 9 skipped; all estimates use the deterministic engine)."
        ),
        models=[],
    )

    return AdminOverviewResponse(
        counts=counts,
        data_freshness=freshness,
        source_verification_summary=verification_summary,
        ml_models_status=ml_status,
    )
