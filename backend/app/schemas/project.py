from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.project import ProjectStatus


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: Optional[str] = Field(default=None, max_length=5000)
    category: str = Field(default="Custom Software Development", max_length=120)
    target_country: str = Field(default="India", max_length=100)
    target_city: Optional[str] = Field(default=None, max_length=100)
    currency: str = Field(default="INR", max_length=10)


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    created_by_user_id: Optional[UUID] = None
    name: str
    description: Optional[str] = None
    category: str
    target_country: str
    target_city: Optional[str] = None
    currency: str
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime
