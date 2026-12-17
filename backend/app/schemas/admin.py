from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel


class FreshnessItem(BaseModel):
    category: str
    name: str
    verification_status: str
    is_demo: bool
    last_updated: date
    age_days: int
    freshness_status: str
    source_url: Optional[str] = None


class VerificationSummaryBucket(BaseModel):
    domain: str
    counts: Dict[str, int]


class MlModelsStatus(BaseModel):
    status: str
    message: str
    models: List[str]
    non_demo_records_count: int = 0
    target_records: int = 500


class AdminCounts(BaseModel):
    org_users: int
    org_audit_logs: int
    pricing_sources: int
    regional_rates: int
    companies: int
    datasets: int
    knowledge_documents: int


class AdminOverviewResponse(BaseModel):
    counts: AdminCounts
    data_freshness: List[FreshnessItem]
    source_verification_summary: List[VerificationSummaryBucket]
    ml_models_status: MlModelsStatus
