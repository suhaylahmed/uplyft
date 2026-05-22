"""Pydantic schemas for interview preparation."""

from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any


class StoryCreate(BaseModel):
    situation: str
    task: str
    action: str
    result: str
    reflection: str = ""
    tags: Optional[List[str]] = None
    is_favorite: bool = False


class StoryUpdate(BaseModel):
    situation: Optional[str] = None
    task: Optional[str] = None
    action: Optional[str] = None
    result: Optional[str] = None
    reflection: Optional[str] = None
    tags: Optional[List[str]] = None
    is_favorite: Optional[bool] = None


class StoryResponse(BaseModel):
    id: str
    situation: str
    task: str
    action: str
    result: str
    reflection: str
    tags: Optional[List[str]] = None
    is_favorite: bool
    source_evaluation_id: Optional[str] = None
    created_at: str
    model_config = ConfigDict(from_attributes=True)


class CompanyIntelResponse(BaseModel):
    id: str
    company_name: str
    process_overview: Optional[Dict[str, Any]] = None
    common_questions: Optional[Dict[str, Any]] = None
    culture_signals: Optional[Dict[str, Any]] = None
    known_quirks: Optional[str] = None
    sources: Optional[Dict[str, Any]] = None
    last_updated: str
    model_config = ConfigDict(from_attributes=True)


class InterviewPrepRequest(BaseModel):
    company: str
    role: Optional[str] = None
    jd_text: Optional[str] = None


class InterviewPrepResponse(BaseModel):
    company_intel: Optional[CompanyIntelResponse] = None
    matched_stories: List[StoryResponse] = []
    suggested_questions: List[str] = []
