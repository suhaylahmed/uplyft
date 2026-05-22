"""Pydantic schemas for scanner routes."""

from pydantic import BaseModel
from typing import Optional, List


class CompanyCreate(BaseModel):
    name: str
    careers_url: str
    ats_type: str = "UNKNOWN"
    api_endpoint: Optional[str] = None


class CompanyResponse(BaseModel):
    id: str
    name: str
    careers_url: str
    ats_type: str
    api_endpoint: Optional[str] = None
    is_default: bool
    is_watched: bool = False

    class Config:
        from_attributes = True


class ScanResult(BaseModel):
    total_found: int
    new_jobs: int
    jobs: List[dict]
