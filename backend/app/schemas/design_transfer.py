"""
Pydantic schemas for Design Transfer feature
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# ================== Resume JSON Schema ==================

class ContactInfo(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    name: str = Field(default="", max_length=200)
    email: str = Field(default="", max_length=255)
    phone: str = Field(default="", max_length=50)
    website: str = Field(default="", max_length=500)
    location: str = Field(default="", max_length=200)
    linkedin: str = Field(default="", max_length=500)


class ExperienceEntry(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    company: str = Field(default="", max_length=200)
    role: str = Field(default="", max_length=200)
    dates: str = Field(default="", max_length=100)
    location: str = Field(default="", max_length=200)
    bullets: List[str] = Field(default_factory=list, max_length=20)


class EducationEntry(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    institution: str = Field(default="", max_length=200)
    degree: str = Field(default="", max_length=200)
    dates: str = Field(default="", max_length=100)
    gpa: str = Field(default="", max_length=20)
    details: List[str] = Field(default_factory=list, max_length=10)


class ProjectEntry(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    name: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=2000)
    technologies: str = Field(default="", max_length=500)
    bullets: List[str] = Field(default_factory=list, max_length=10)


class SkillCategory(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    category: str = Field(default="", max_length=100)
    items: List[str] = Field(default_factory=list, max_length=50)


class ResumeJSON(BaseModel):
    """Full structured resume data"""
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = Field(default="", max_length=3000)
    experience: List[ExperienceEntry] = Field(default_factory=list, max_length=20)
    education: List[EducationEntry] = Field(default_factory=list, max_length=10)
    projects: List[ProjectEntry] = Field(default_factory=list, max_length=20)
    skills: List[SkillCategory] = Field(default_factory=list, max_length=20)


# ================== Template Spec Schema ==================

class TemplateSpec(BaseModel):
    """Design template specification extracted from target image"""
    layout: Dict[str, Any] = Field(default_factory=dict)
    regions: List[Dict[str, Any]] = Field(default_factory=list)
    slot_mapping: Dict[str, List[str]] = Field(default_factory=dict)
    styling: Dict[str, Any] = Field(default_factory=dict)


# ================== API Response Schemas ==================

class DesignTransferStartResponse(BaseModel):
    job_id: str
    status: str = "processing"
    message: str = "Design transfer started"


class DesignTransferStatusResponse(BaseModel):
    job_id: str
    status: str  # "processing", "completed", "failed"
    step: str = ""  # current step name
    progress: int = 0  # 0-100
    error: Optional[str] = None


class ResumeJSONResponse(BaseModel):
    job_id: str
    resume_json: ResumeJSON


class PreviewResponse(BaseModel):
    job_id: str
    preview_html: str


class ExportRequest(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    format: str = Field(default="design", pattern=r'^(design|ats)$')  # "design" or "ats"


class ExportResponse(BaseModel):
    success: bool = True
    message: str = ""
