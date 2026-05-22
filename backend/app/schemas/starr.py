"""Pydantic schemas for STAR+R strategy generation."""

from pydantic import BaseModel
from typing import List, Optional


class StarRQuestion(BaseModel):
    question: str
    category: str = "General"


class StarRGenerateRequest(BaseModel):
    questions: List[StarRQuestion]
    job_title: str = ""
    company: str = ""
    job_description_summary: str = ""


class StarRStrategy(BaseModel):
    question: str
    category: str
    situation: str
    task: str
    action: str
    result: str
    reflection: str


class StarRGenerateResponse(BaseModel):
    strategies: List[StarRStrategy]
