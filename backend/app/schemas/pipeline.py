"""Pydantic schemas for pipeline routes."""

from pydantic import BaseModel, Field
from typing import Optional, List


class PipelineItemCreate(BaseModel):
    url: Optional[str] = None
    jd_text: Optional[str] = None
    company_name: Optional[str] = None
    role_title: Optional[str] = None


class BulkPipelineCreate(BaseModel):
    items: List[PipelineItemCreate] = Field(..., min_length=1, max_length=50)


class PipelineItemResponse(BaseModel):
    id: str
    url: Optional[str] = None
    jd_text: Optional[str] = None
    company_name: Optional[str] = None
    role_title: Optional[str] = None
    source: str
    status: str
    evaluation_id: Optional[str] = None
    created_at: str

    class Config:
        from_attributes = True
