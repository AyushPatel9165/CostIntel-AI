from typing import List, Literal

from pydantic import BaseModel, ConfigDict, Field


class StructuredRequirementOutput(BaseModel):
    """Strict Pydantic schema for requirement extraction.

    Deliberately contains NO cost, rate, hour, or price fields so an LLM can never
    inject numerical pricing into the estimation pipeline.
    """

    model_config = ConfigDict(extra="forbid")

    category: str = Field(min_length=2, max_length=120)
    business_objective: str = Field(min_length=2, max_length=2000)
    functional_requirements: List[str] = Field(default_factory=list)
    non_functional_requirements: List[str] = Field(default_factory=list)
    modules: List[str] = Field(default_factory=list)
    user_roles: List[str] = Field(default_factory=list)
    integrations: List[str] = Field(default_factory=list)
    data_volume: Literal["low", "medium", "high", "enterprise", "unknown"] = "unknown"
    security_level: Literal["standard", "enhanced", "regulated", "unknown"] = "unknown"
    performance_requirements: str = "unknown"
    scalability: str = "unknown"
    availability_tier: str = "unknown"
    deployment_type: str = "unknown"
    maintenance_requirements: str = "unknown"
    complexity_level: Literal["low", "medium", "high", "enterprise", "unknown"] = "unknown"
    missing_fields: List[str] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)
