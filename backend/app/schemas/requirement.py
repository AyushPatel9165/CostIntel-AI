from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnalyzeProjectRequest(BaseModel):
    description: str = Field(min_length=5, max_length=15000)
    answers: Optional[Dict[str, str]] = None
    provider: Optional[str] = Field(default=None, pattern="^(gemini|ollama|rules_only)$")


class ProjectRequirementUpdateRequest(BaseModel):
    category: Optional[str] = Field(default=None, min_length=2, max_length=120)
    business_objective: Optional[str] = Field(default=None, max_length=5000)
    functional_requirements: Optional[List[str]] = None
    non_functional_requirements: Optional[List[str]] = None
    modules: Optional[List[str]] = None
    user_roles: Optional[List[str]] = None
    integrations: Optional[List[str]] = None
    security_level: Optional[str] = Field(default=None, max_length=50)
    complexity_level: Optional[str] = Field(default=None, max_length=50)
    data_volume: Optional[str] = Field(default=None, max_length=50)
    performance_requirements: Optional[str] = Field(default=None, max_length=120)
    scalability: Optional[str] = Field(default=None, max_length=120)
    availability_tier: Optional[str] = Field(default=None, max_length=50)
    deployment_type: Optional[str] = Field(default=None, max_length=50)
    maintenance_requirements: Optional[str] = Field(default=None, max_length=255)
    region: Optional[str] = Field(default=None, max_length=100)
    city: Optional[str] = Field(default=None, max_length=100)
    rate_type: Optional[str] = Field(default=None, max_length=50)
    currency: Optional[str] = Field(default=None, max_length=10)


class ProjectRequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    organization_id: UUID
    category: str
    business_objective: Optional[str] = None
    raw_description: Optional[str] = None
    functional_requirements: List[str]
    non_functional_requirements: List[str]
    modules: List[str]
    user_roles: List[str]
    integrations: List[str]
    security_level: str
    complexity_level: str
    data_volume: str
    performance_requirements: Optional[str] = None
    scalability: Optional[str] = None
    availability_tier: str
    deployment_type: str
    maintenance_requirements: Optional[str] = None
    missing_fields: List[str]
    follow_up_questions: List[str]
    analyzer_provider: str
    rate_type: str
    region: str
    city: Optional[str] = None
    currency: str
    privacy_notice: Optional[str] = None
    updated_at: datetime


class ScopeTaskItem(BaseModel):
    id: Optional[UUID] = None
    title: str = Field(min_length=2, max_length=255)
    role_code: str = Field(min_length=2, max_length=80)
    complexity: str = Field(default="medium", max_length=50)
    estimated_hours: Optional[Decimal] = Field(default=None, gt=0)
    risk_allowance_hours: Optional[Decimal] = Field(default=None, ge=0)
    infrastructure_requirement: str = Field(default="Standard", max_length=255)
    dependencies: List[str] = Field(default_factory=list)


class ScopeUpdateRequest(BaseModel):
    regenerate_from_requirements: bool = True
    tasks: Optional[List[ScopeTaskItem]] = None


class ScopeModuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    complexity: str
    sort_order: int


class ScopeTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    role_code: str
    complexity: str
    estimated_hours: Decimal
    risk_allowance_hours: Decimal
    infrastructure_requirement: Optional[str] = None
    dependencies: List[str]


class ScopeBreakdownResponse(BaseModel):
    project_id: UUID
    modules: List[ScopeModuleResponse]
    tasks: List[ScopeTaskResponse]
    hours_source: str = "deterministic_wbs_engine"
