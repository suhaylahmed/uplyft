"""
Database module initialization
"""
from app.db.database import Base, engine, get_db, SessionLocal
from app.db.models import (
    User,
    UserSession,
    Resume,
    ResumeVersion,
    JobApplication,
    ActivityLog,
    DashboardMetric,
    Skill,
    Keyword,
    ResumeSkill,
    ResumeKeyword,
    AIInsight,
    UserStreak,
    WeeklyGoal,
    UserJobSearch,
)

__all__ = [
    "Base",
    "engine",
    "get_db",
    "SessionLocal",
    "User",
    "UserSession",
    "Resume",
    "ResumeVersion",
    "JobApplication",
    "ActivityLog",
    "DashboardMetric",
    "Skill",
    "Keyword",
    "ResumeSkill",
    "ResumeKeyword",
    "AIInsight",
    "UserStreak",
    "WeeklyGoal",
    "UserJobSearch",
]