from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class CurrencyTotalItem(BaseModel):
    currency: str
    estimate_count: int
    total_expected_value: Decimal
    average_expected_cost: Decimal
    min_expected_cost: Decimal
    max_expected_cost: Decimal
    includes_demo_data: bool


class CategoryCostItem(BaseModel):
    category: str
    currency: str
    project_count: int
    estimate_count: int
    total_expected_cost: Decimal
    average_expected_cost: Decimal


class RegionalComparisonItem(BaseModel):
    region: str
    city: Optional[str] = None
    currency: str
    estimate_count: int
    average_expected_cost: Decimal
    uses_demo_rates: bool


class ComplexityCountItem(BaseModel):
    complexity: str
    count: int


class CompanyComparisonActivity(BaseModel):
    total_companies_in_db: int
    demo_companies_count: int
    verified_companies_count: int
    comparison_events_count: int
    last_activity_at: Optional[datetime] = None


class RecentEstimateItem(BaseModel):
    id: UUID
    project_id: UUID
    project_name: str
    category: str
    region: str
    city: Optional[str] = None
    currency: str
    minimum_total: Decimal
    expected_total: Decimal
    premium_total: Decimal
    confidence_level: str
    uses_demo_rates: bool
    created_at: datetime


class RecentQuotationItem(BaseModel):
    id: UUID
    project_id: UUID
    project_name: str
    vendor_name: str
    quoted_amount: Optional[Decimal] = None
    currency: str
    status: str
    findings_count: int
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    is_empty: bool
    projects_analyzed: int
    estimates_count: int
    quotations_count: int
    includes_demo_data: bool
    currency_totals: List[CurrencyTotalItem]
    cost_breakdown_by_category: List[CategoryCostItem]
    regional_pricing_comparison: List[RegionalComparisonItem]
    complexity_distribution: List[ComplexityCountItem]
    company_comparison_activity: CompanyComparisonActivity
    recent_estimates: List[RecentEstimateItem]
    recent_quotations: List[RecentQuotationItem]
