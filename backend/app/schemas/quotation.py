from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class QuotationLineItemPayload(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    category: str = Field(default="development", max_length=80)
    amount: Decimal = Field(ge=0)
    currency: str = Field(default="INR", max_length=10)
    is_recurring: bool = False
    notes: Optional[str] = None


class QuotationLineItemResponse(QuotationLineItemPayload):
    model_config = ConfigDict(from_attributes=True)

    id: UUID


class RiskFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    quotation_id: UUID
    finding_type: str
    severity: str
    confidence: str
    title: str
    explanation: str
    evidence: Dict[str, Any]
    suggested_question: str
    created_at: datetime


class QuotationUpdateRequest(BaseModel):
    vendor_name: Optional[str] = None
    quoted_amount: Optional[Decimal] = None
    currency: Optional[str] = None
    scope_summary: Optional[str] = None
    modules: Optional[List[str]] = None
    timeline_weeks: Optional[Decimal] = None
    timeline_text: Optional[str] = None
    team_composition: Optional[str] = None
    technology_stack: Optional[List[str]] = None
    infrastructure: Optional[str] = None
    maintenance_terms: Optional[str] = None
    payment_terms: Optional[str] = None
    exclusions: Optional[List[str]] = None
    warranty: Optional[str] = None
    support_terms: Optional[str] = None
    recurring_charges: Optional[Decimal] = None
    recurring_charges_note: Optional[str] = None
    line_items: Optional[List[QuotationLineItemPayload]] = None


class QuotationCompareRequest(BaseModel):
    estimate_id: Optional[UUID] = None


class QuotationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    project_id: UUID
    document_id: Optional[UUID] = None
    estimate_id: Optional[UUID] = None
    vendor_name: str
    quoted_amount: Optional[Decimal] = None
    currency: str
    scope_summary: str
    modules: List[str]
    timeline_weeks: Optional[Decimal] = None
    timeline_text: str
    team_composition: str
    technology_stack: List[str]
    infrastructure: str
    maintenance_terms: str
    payment_terms: str
    exclusions: List[str]
    warranty: str
    support_terms: str
    recurring_charges: Optional[Decimal] = None
    recurring_charges_note: str
    extraction_provider: str
    llm_consent_given: bool
    status: str
    comparison_summary: Optional[Dict[str, Any]] = None
    ocr_status: Optional[str] = None
    line_items: List[QuotationLineItemResponse] = Field(default_factory=list)
    findings: List[RiskFindingResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
