from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field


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

    @computed_field
    @property
    def component_sourcing(self) -> Dict[str, str]:
        wbs = (self.scenarios.get("expected") or {}).get("wbs_tasks") or []
        any_labour_demo = any(bool(t.get("is_demo")) for t in wbs)
        all_missing = len(wbs) > 0 and all(bool(t.get("rate_missing")) for t in wbs)
        labour = "DEMO" if any_labour_demo else ("unavailable" if all_missing else "sourced")

        def _is_demo(*keys: str) -> bool:
            for k in keys:
                just = str((self.config_snapshot.get(k) or {}).get("justification", "")).lower()
                if "demo" in just:
                    return True
            return False

        has_sourced_cloud = "_cloud_pricing_sourced" in self.config_snapshot
        return {
            "labour": labour,
            "infra": (
                "partially sourced"
                if has_sourced_cloud and _is_demo("infra_setup_base_amount")
                else ("DEMO" if _is_demo("infra_setup_base_amount") else "sourced")
            ),
            "licenses": (
                "DEMO"
                if _is_demo("software_licenses_base_amount", "third_party_per_integration_amount")
                else "sourced"
            ),
            "monthly": (
                "partially sourced"
                if has_sourced_cloud
                and _is_demo(
                    "monthly_apis_base_amount",
                    "monthly_subscriptions_base_amount",
                    "monthly_monitoring_base_amount",
                    "monthly_support_base_amount",
                )
                else (
                    "DEMO"
                    if _is_demo(
                        "monthly_cloud_base_amount",
                        "monthly_apis_base_amount",
                        "monthly_subscriptions_base_amount",
                        "monthly_monitoring_base_amount",
                        "monthly_support_base_amount",
                    )
                    else "sourced"
                )
            ),
            "ratios": "assumption",
            "tax_gst": "sourced" if (self.region or "").strip().lower() == "india" else "assumption",
        }

    @computed_field
    @property
    def is_partial(self) -> bool:
        return self.missing_rates_count > 0

    @computed_field
    @property
    def estimate_status(self) -> str:
        return "partial" if self.missing_rates_count > 0 else "complete"

    @computed_field
    @property
    def missing_roles(self) -> List[str]:
        wbs = (self.scenarios.get("expected") or {}).get("wbs_tasks") or []
        return sorted({str(t.get("role_code")) for t in wbs if t.get("rate_missing")})

    @computed_field
    @property
    def rate_type_notice(self) -> Optional[str]:
        if (self.rate_type or "").lower() == "employee":
            return (
                "Employee cost (annual salary converted via documented benefits, overhead, "
                "and utilization) — agency billing rate nahi."
            )
        return None
