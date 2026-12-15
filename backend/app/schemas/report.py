from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ReportCreateRequest(BaseModel):
    estimate_id: Optional[UUID] = None


class ProjectReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    project_id: UUID
    estimate_id: Optional[UUID] = None
    report_format: str
    title: str
    file_size_bytes: int
    uses_demo_data: bool
    confidence_level: str
    created_at: datetime
