from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ExplicitTaskRequest(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    role_code: str = Field(min_length=2, max_length=80)
    estimated_hours: Decimal = Field(gt=0, le=50000)
    complexity: str = Field(default="medium", max_length=50)
    risk_allowance_hours: Decimal = Field(default=Decimal("0.00"), ge=0, le=10000)
    infrastructure_requirement: str = Field(default="Standard", max_length=255)
    dependencies: List[str] = Field(default_factory=list)


class EstimateCreateRequest(BaseModel):
    project_id: Optional[UUID] = None
    project_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    business_objective: Optional[str] = Field(default=None, max_length=5000)
    category: str = Field(default="Custom Software Development", max_length=120)
    modules: List[str] = Field(default_factory=list)
    integrations: List[str] = Field(default_factory=list)
    complexity_level: str = Field(default="medium", pattern="^(low|medium|high|enterprise)$")
    security_level: str = Field(default="standard", pattern="^(standard|enhanced|regulated)$")
    data_volume: str = Field(default="medium", pattern="^(low|medium|high|enterprise)$")
    availability_tier: str = Field(default="standard", max_length=50)
    deployment_type: str = Field(default="cloud", max_length=50)
    region: str = Field(default="India", max_length=100)
    city: Optional[str] = Field(default="Bengaluru", max_length=100)
    rate_type: str = Field(
        default="agency",
        pattern="^(employee|freelancer|agency|consulting|enterprise)$",
    )
    currency: str = Field(default="INR", max_length=10)
    strict_rates: bool = False
    explicit_tasks: Optional[List[ExplicitTaskRequest]] = None


class EstimateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    organization_id: UUID
    requirement_id: Optional[UUID] = None
    engine_version: str
    currency: str
    region: str
    city: Optional[str] = None
    rate_type: str
    confidence_level: str
    data_coverage_pct: Decimal
    uses_demo_rates: bool
    missing_rates_count: int
    warnings: List[str]
    scenarios: Dict[str, Any]
    config_snapshot: Dict[str, Any]
    created_at: datetime
