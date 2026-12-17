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
from app.models.costing import CostEstimate, PricingSource, RegionalRate
from app.models.knowledge import KnowledgeDocument
from app.models.ml import MLModelVersion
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


@router.get("/chat-telemetry", response_model=dict)
def get_chat_telemetry_summary(
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """Org-wise chatbot observability summary (latency, provider, guard triggers, fallback)."""
    logs = db.scalars(
        select(AuditLog)
        .where(
            AuditLog.organization_id == current_user.organization_id,
            AuditLog.action == "chat.turn_telemetry",
        )
        .order_by(AuditLog.created_at.desc())
        .limit(500)
    ).all()
    total = len(logs)
    latencies: List[float] = []
    guard_triggers = 0
    fallback_count = 0
    error_count = 0
    by_provider: Dict[str, int] = defaultdict(int)
    token_usage = {
        "prompt_token_count": 0,
        "candidates_token_count": 0,
        "total_token_count": 0,
    }
    for row in logs:
        d = row.details if isinstance(row.details, dict) else {}
        if "latency_ms" in d:
            latencies.append(float(d["latency_ms"]))
        guard_triggers += sum(
            bool(d.get(key))
            for key in (
                "number_guard_triggered",
                "injection_guard_triggered",
                "accusation_guard_triggered",
                "unsafe_output_blocked",
                "harmful_request_blocked",
            )
        )
        guard_triggers += len(d.get("masked_pii_types") or [])
        if d.get("fallback_used"):
            fallback_count += 1
        if d.get("provider_error") or d.get("turn_error"):
            error_count += 1
        prov = str(d.get("provider") or "unknown")
        by_provider[prov] += 1
        reported_usage = d.get("token_usage")
        if d.get("token_usage_source") == "provider" and isinstance(reported_usage, dict):
            for key in token_usage:
                value = reported_usage.get(key)
                if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                    token_usage[key] += value
    avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else 0.0
    return {
        "organization_id": str(current_user.organization_id),
        "total_turns": total,
        "avg_latency_ms": avg_latency,
        "guard_trigger_count": guard_triggers,
        "fallback_count": fallback_count,
        "fallback_rate": round(fallback_count / total, 4) if total else 0.0,
        "error_count": error_count,
        "error_rate": round(error_count / total, 4) if total else 0.0,
        "token_usage": token_usage,
        "by_provider": dict(by_provider),
    }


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

    non_demo_count = int(
        db.scalar(
            select(func.count())
            .select_from(CostEstimate)
            .where(CostEstimate.uses_demo_rates.is_(False))
        )
        or 0
    )
    active_models = db.scalars(
        select(MLModelVersion).where(MLModelVersion.status == "active")
    ).all()
    if active_models and non_demo_count >= 500:
        ml_status = MlModelsStatus(
            status="active_advisory",
            message=f"{len(active_models)} advisory ML model(s) registered ({non_demo_count}/500+ non-demo records). Never overrides deterministic engine.",
            models=[f"{m.model_name}:{m.version}" for m in active_models],
            non_demo_records_count=non_demo_count,
            target_records=500,
        )
    else:
        ml_status = MlModelsStatus(
            status="not_trained",
            message=(
                f"No ML models trained — insufficient data (target 500). "
                f"Non-demo records available: {non_demo_count}/500 "
                "(all estimates use the deterministic engine)."
            ),
            models=[],
            non_demo_records_count=non_demo_count,
            target_records=500,
        )

    return AdminOverviewResponse(
        counts=counts,
        data_freshness=freshness,
        source_verification_summary=verification_summary,
        ml_models_status=ml_status,
    )
