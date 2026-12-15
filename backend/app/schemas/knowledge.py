from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: Optional[UUID] = None
    title: str
    document_type: str
    source_url: str
    publisher: str
    license: str
    retrieved_at: date
    verification_status: str
    visibility: str
    is_demo: bool
    original_filename: Optional[str] = None
    ingestion_status: str
    ingestion_error: Optional[str] = None
    chunk_count: int
    created_at: datetime
    updated_at: datetime


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    verification_status: Optional[str] = None
    document_type: Optional[str] = None


class KnowledgeHitResponse(BaseModel):
    document_id: str
    title: str
    document_type: str
    source_url: str
    publisher: str
    license: str
    retrieved_at: str
    verification_status: str
    visibility: str
    is_demo: bool
    page_or_section: Optional[str] = None
    chunk_text: str
    score: float


class KnowledgeSearchResponse(BaseModel):
    found: bool
    mode: str
    semantic_available: bool
    message: str
    hits: List[KnowledgeHitResponse]


class SimilarProjectItem(BaseModel):
    project_id: str
    name: str
    category: str
    similarity_score: float
    estimate_id: Optional[str] = None
    currency: str
    expected_cost: Optional[float] = None
