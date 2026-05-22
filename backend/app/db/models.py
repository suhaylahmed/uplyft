"""
SQLAlchemy database models for Resume Job Match application
"""
import uuid
from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    Date,
    DateTime,
    Text,
    ForeignKey,
    Table,
    JSON,
    Enum,
    Index,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func
import enum

from app.db.database import Base


# Enums
# NOTE: Values MUST be uppercase to match the PostgreSQL enum types
# created by alembic migration 001_initial_schema.py
class AuthProvider(str, enum.Enum):
    EMAIL = "EMAIL"
    GOOGLE = "GOOGLE"


class ApplicationStatus(str, enum.Enum):
    DISCOVERED = "DISCOVERED"
    EVALUATED = "EVALUATED"
    APPLIED = "APPLIED"
    SCREENING = "SCREENING"
    RESPONDED = "RESPONDED"
    INTERVIEW = "INTERVIEW"
    OFFER = "OFFER"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"
    DISCARDED = "DISCARDED"
    SKIPPED = "SKIPPED"


class EvaluationArchetype(str, enum.Enum):
    PLATFORM_INFRA = "PLATFORM_INFRA"
    AGENTIC_ML = "AGENTIC_ML"
    PRODUCT_MANAGEMENT = "PRODUCT_MANAGEMENT"
    SOLUTIONS_ARCHITECT = "SOLUTIONS_ARCHITECT"
    FIELD_DEVELOPER_ENGINEER = "FIELD_DEVELOPER_ENGINEER"
    TRANSFORMATION = "TRANSFORMATION"


class PipelineStatus(str, enum.Enum):
    PENDING = "PENDING"
    EVALUATING = "EVALUATING"
    EVALUATED = "EVALUATED"
    SKIPPED = "SKIPPED"


class LegitimacyTier(str, enum.Enum):
    HIGH_CONFIDENCE = "HIGH_CONFIDENCE"
    PROCEED_WITH_CAUTION = "PROCEED_WITH_CAUTION"
    SUSPICIOUS = "SUSPICIOUS"


class FollowUpType(str, enum.Enum):
    POST_APPLY = "POST_APPLY"
    POST_INTERVIEW = "POST_INTERVIEW"
    POST_OFFER = "POST_OFFER"
    CUSTOM = "CUSTOM"


class TransactionType(str, enum.Enum):
    PURCHASE = "PURCHASE"
    SUBSCRIPTION_GRANT = "SUBSCRIPTION_GRANT"
    FEATURE_USE = "FEATURE_USE"
    REFUND = "REFUND"
    ADMIN_ADJUSTMENT = "ADMIN_ADJUSTMENT"


class ATSType(str, enum.Enum):
    GREENHOUSE = "GREENHOUSE"
    ASHBY = "ASHBY"
    LEVER = "LEVER"
    BAMBOOHR = "BAMBOOHR"
    WORKDAY = "WORKDAY"
    UNKNOWN = "UNKNOWN"


class ActivityType(str, enum.Enum):
    RESUME_TAILORED = "RESUME_TAILORED"
    RESUME_CREATED = "RESUME_CREATED"
    RESUME_UPDATED = "RESUME_UPDATED"
    JOB_APPLIED = "JOB_APPLIED"
    REVIEW_COMPLETED = "REVIEW_COMPLETED"
    COVER_LETTER_GENERATED = "COVER_LETTER_GENERATED"
    SKILL_ADDED = "SKILL_ADDED"
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"


class InsightType(str, enum.Enum):
    TIP = "TIP"
    INSIGHT = "INSIGHT"
    WARNING = "WARNING"
    ACHIEVEMENT = "ACHIEVEMENT"


class ResumeTag(str, enum.Enum):
    CURRENT = "CURRENT"
    FAVORITE = "FAVORITE"
    ARCHIVED = "ARCHIVED"
    DRAFT = "DRAFT"


# Association tables for many-to-many relationships
resume_skills_table = Table(
    "resume_skills",
    Base.metadata,
    Column("resume_id", String(36), ForeignKey("resumes.id", ondelete="CASCADE")),
    Column("skill_id", String(36), ForeignKey("skills.id", ondelete="CASCADE")),
    Column("proficiency_level", Integer, default=1),  # 1-5 scale
    Column("extracted_at", DateTime, default=func.now()),
)

resume_keywords_table = Table(
    "resume_keywords",
    Base.metadata,
    Column("resume_id", String(36), ForeignKey("resumes.id", ondelete="CASCADE")),
    Column("keyword_id", String(36), ForeignKey("keywords.id", ondelete="CASCADE")),
    Column("frequency", Integer, default=1),
    Column("extracted_at", DateTime, default=func.now()),
)

user_company_watches = Table(
    "user_company_watches",
    Base.metadata,
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("company_id", String(36), ForeignKey("tracked_companies.id", ondelete="CASCADE"), primary_key=True),
    Column("created_at", DateTime, default=func.now()),
)


class User(Base):
    """User account information"""
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    picture: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Authentication
    auth_provider: Mapped[AuthProvider] = mapped_column(Enum(AuthProvider), default=AuthProvider.EMAIL)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    salt: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    google_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    
    # Account status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Subscription & Billing
    subscription_tier: Mapped[str] = mapped_column(String(50), default="free")
    billing_cycle: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    ai_credits: Mapped[int] = mapped_column(Integer, default=10)  # Free tier credits - lifetime limit
    plan_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    pack_credits_balance: Mapped[int] = mapped_column(Integer, default=0)
    free_status_started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    sessions: Mapped[List["UserSession"]] = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    resumes: Mapped[List["Resume"]] = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    job_applications: Mapped[List["JobApplication"]] = relationship("JobApplication", back_populates="user", cascade="all, delete-orphan")
    activities: Mapped[List["ActivityLog"]] = relationship("ActivityLog", back_populates="user", cascade="all, delete-orphan")
    dashboard_metrics: Mapped[Optional["DashboardMetric"]] = relationship("DashboardMetric", back_populates="user", uselist=False, cascade="all, delete-orphan")
    streak: Mapped[Optional["UserStreak"]] = relationship("UserStreak", back_populates="user", uselist=False, cascade="all, delete-orphan")
    weekly_goal: Mapped[Optional["WeeklyGoal"]] = relationship("WeeklyGoal", back_populates="user", uselist=False, cascade="all, delete-orphan")
    ai_insights: Mapped[List["AIInsight"]] = relationship("AIInsight", back_populates="user", cascade="all, delete-orphan")
    job_search: Mapped[Optional["UserJobSearch"]] = relationship("UserJobSearch", back_populates="user", uselist=False, cascade="all, delete-orphan")
    settings: Mapped[Optional["UserSettings"]] = relationship("UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan")
    generated_resumes: Mapped[List["GeneratedResume"]] = relationship("GeneratedResume", back_populates="user", cascade="all, delete-orphan")
    watched_companies: Mapped[List["TrackedCompany"]] = relationship(
        "TrackedCompany", secondary=user_company_watches, backref="watchers"
    )

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, name={self.name})>"


class UserSettings(Base):
    """User preferences and dashboard state"""
    __tablename__ = "user_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    
    # Preferences
    theme: Mapped[str] = mapped_column(String(20), default="system")
    email_notifications: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # State tracking from frontend
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    checklist_state: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # Stores {"0": True, "1": False}
    
    # Career-ops migration: archetype and filter preferences
    preferred_archetypes: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    title_filter_positive: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    title_filter_negative: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="settings")

    def __repr__(self):
        return f"<UserSettings(user_id={self.user_id}, theme={self.theme})>"


class UserSession(Base):
    """User session tokens for authentication"""
    __tablename__ = "user_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    
    # Session metadata
    device_info: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    last_active_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="sessions")

    def __repr__(self):
        return f"<UserSession(id={self.id}, user_id={self.user_id}, is_active={self.is_active})>"


class CreditTransaction(Base):
    """Tracks all credit changes for audit trail"""
    __tablename__ = "credit_transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    amount: Mapped[int] = mapped_column(Integer, nullable=False)  # positive = added, negative = spent
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)

    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    reference_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # External payment ID
    feature_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Relationships
    user: Mapped["User"] = relationship("User", backref="credit_transactions")

    # Indexes
    __table_args__ = (
        Index("ix_credit_transactions_user_created", "user_id", "created_at"),
        Index("ix_credit_transactions_type", "transaction_type"),
        Index("ix_credit_transactions_reference", "reference_id"),
    )

    def __repr__(self):
        return f"<CreditTransaction(id={self.id}, user_id={self.user_id}, amount={self.amount}, type={self.transaction_type})>"


class Resume(Base):
    """Base resume information"""
    __tablename__ = "resumes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Resume metadata
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_base_resume: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Parsed content
    raw_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parsed_content: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # File storage
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # pdf, docx
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="resumes")
    versions: Mapped[List["ResumeVersion"]] = relationship("ResumeVersion", back_populates="resume", cascade="all, delete-orphan")
    skills: Mapped[List["Skill"]] = relationship("Skill", secondary=resume_skills_table, back_populates="resumes")
    keywords: Mapped[List["Keyword"]] = relationship("Keyword", secondary=resume_keywords_table, back_populates="resumes")

    def __repr__(self):
        return f"<Resume(id={self.id}, name={self.name}, user_id={self.user_id})>"


class ResumeVersion(Base):
    """Versions of a resume tailored for specific jobs"""
    __tablename__ = "resume_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    resume_id: Mapped[str] = mapped_column(String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Version info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    tag: Mapped[Optional[ResumeTag]] = mapped_column(Enum(ResumeTag), nullable=True)
    
    # Job target
    job_target: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    company_target: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    job_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Tailored content
    tailored_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changes_made: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # Store diff/changes
    
    # Match analysis
    match_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    missing_keywords: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    suggestions: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    
    # File storage
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    resume: Mapped["Resume"] = relationship("Resume", back_populates="versions")

    def __repr__(self):
        return f"<ResumeVersion(id={self.id}, name={self.name}, resume_id={self.resume_id})>"


class JobApplication(Base):
    """Job application tracking"""
    __tablename__ = "job_applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_version_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("resume_versions.id", ondelete="SET NULL"), nullable=True)
    
    # Job details
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    position: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    job_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    job_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    salary_range: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Application status
    status: Mapped[ApplicationStatus] = mapped_column(Enum(ApplicationStatus), default=ApplicationStatus.APPLIED)
    
    # Timeline
    applied_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    first_response_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    interview_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    offer_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    rejected_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Notes
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="job_applications")
    resume_version: Mapped[Optional["ResumeVersion"]] = relationship("ResumeVersion")

    def __repr__(self):
        return f"<JobApplication(id={self.id}, company={self.company}, position={self.position}, status={self.status})>"


class ActivityLog(Base):
    """User activity tracking for dashboard"""
    __tablename__ = "activity_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Activity details
    activity_type: Mapped[ActivityType] = mapped_column(Enum(ActivityType), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Related entities
    resume_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    job_application_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    
    # Metadata (using 'meta_data' to avoid SQLAlchemy reserved word conflict)
    meta_data: Mapped[Optional[dict]] = mapped_column("metadata", JSON, nullable=True)
    
    # Timestamp
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), index=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="activities")

    def __repr__(self):
        return f"<ActivityLog(id={self.id}, type={self.activity_type}, title={self.title})>"


class DashboardMetric(Base):
    """Cached dashboard metrics for performance"""
    __tablename__ = "dashboard_metrics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    
    # Stats counters
    resumes_generated: Mapped[int] = mapped_column(Integer, default=0)
    cover_letters_generated: Mapped[int] = mapped_column(Integer, default=0)
    reviews_done: Mapped[int] = mapped_column(Integer, default=0)
    applications_submitted: Mapped[int] = mapped_column(Integer, default=0)
    interviews_landed: Mapped[int] = mapped_column(Integer, default=0)
    success_rate: Mapped[int] = mapped_column(Integer, default=0)  # Percentage
    
    # Scorecard data (cached)
    ats_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    keyword_coverage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    resume_health: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    overall_grade: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    
    # Funnel data (cached as JSON)
    funnel_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Latest resume rating results (persisted across sessions)
    latest_rating: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    # Rating history for trend chart
    rating_history: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    
    # Timestamps
    calculated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="dashboard_metrics")

    def __repr__(self):
        return f"<DashboardMetric(user_id={self.user_id}, ats_score={self.ats_score})>"


class Skill(Base):
    """Skills database for tracking and analysis"""
    __tablename__ = "skills"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # e.g., "Technical", "Soft Skills"
    
    # Market data
    market_demand: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 0-100
    trend: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # "up", "down", "stable"
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    
    # Relationships
    resumes: Mapped[List["Resume"]] = relationship("Resume", secondary=resume_skills_table, back_populates="skills")

    def __repr__(self):
        return f"<Skill(id={self.id}, name={self.name}, category={self.category})>"


class Keyword(Base):
    """Keywords for ATS analysis"""
    __tablename__ = "keywords"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    word: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # e.g., "Technical", "Industry"
    
    # Importance weight
    weight: Mapped[int] = mapped_column(Integer, default=1)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    
    # Relationships
    resumes: Mapped[List["Resume"]] = relationship("Resume", secondary=resume_keywords_table, back_populates="keywords")

    def __repr__(self):
        return f"<Keyword(id={self.id}, word={self.word})>"


class ResumeSkill(Base):
    """Association model for resume-skills with additional metadata"""
    __tablename__ = "resume_skill_associations"

    resume_id: Mapped[str] = mapped_column(String(36), ForeignKey("resumes.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(String(36), ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    proficiency_level: Mapped[int] = mapped_column(Integer, default=1)
    extracted_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class ResumeKeyword(Base):
    """Association model for resume-keywords with frequency"""
    __tablename__ = "resume_keyword_associations"

    resume_id: Mapped[str] = mapped_column(String(36), ForeignKey("resumes.id", ondelete="CASCADE"), primary_key=True)
    keyword_id: Mapped[str] = mapped_column(String(36), ForeignKey("keywords.id", ondelete="CASCADE"), primary_key=True)
    frequency: Mapped[int] = mapped_column(Integer, default=1)
    extracted_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class AIInsight(Base):
    """AI-generated insights and coaching tips"""
    __tablename__ = "ai_insights"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Insight content
    insight_type: Mapped[InsightType] = mapped_column(Enum(InsightType), nullable=False)
    icon: Mapped[str] = mapped_column(String(10), default="💡")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Context
    context_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # e.g., {"resume_id": "...", "job_id": "..."}
    
    # Status
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    is_dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Priority (lower = higher priority)
    priority: Mapped[int] = mapped_column(Integer, default=10)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="ai_insights")

    def __repr__(self):
        return f"<AIInsight(id={self.id}, type={self.insight_type}, priority={self.priority})>"


class UserStreak(Base):
    """User activity streak tracking"""
    __tablename__ = "user_streaks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    
    # Streak data
    current_streak: Mapped[int] = mapped_column(Integer, default=0)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Tracking
    last_active_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    streak_started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="streak")

    def __repr__(self):
        return f"<UserStreak(user_id={self.user_id}, current_streak={self.current_streak})>"


class WeeklyGoal(Base):
    """Weekly goals for users"""
    __tablename__ = "weekly_goals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    
    # Goal data
    target: Mapped[int] = mapped_column(Integer, default=5)
    current: Mapped[int] = mapped_column(Integer, default=0)
    label: Mapped[str] = mapped_column(String(50), default="applications")
    
    # Week tracking
    week_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    week_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="weekly_goal")

    def __repr__(self):
        return f"<WeeklyGoal(user_id={self.user_id}, current={self.current}/{self.target})>"


class UserJobSearch(Base):
    """Stores user's latest job search results and profile"""
    __tablename__ = "user_job_searches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    
    # Job search profile (from resume analysis)
    job_title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    alternative_titles: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    skill_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    years_experience: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    key_skills: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    search_keywords: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    search_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommended_search_terms: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    
    # Latest job results (stored as JSON)
    latest_jobs: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    total_jobs_found: Mapped[int] = mapped_column(Integer, default=0)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="job_search")

    def __repr__(self):
        return f"<UserJobSearch(user_id={self.user_id}, job_title={self.job_title})>"


class ResumeBuilder(Base):
    """Resume Builder data - stores structured resume JSON for the builder feature"""
    __tablename__ = "resume_builders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Resume content
    resume_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    selected_template_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="ats_classic")

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<ResumeBuilder(user_id={self.user_id}, template={self.selected_template_id})>"


class LearningItemType(str, enum.Enum):
    """Types of learning items"""
    CERTIFICATION = "CERTIFICATION"
    RESOURCE = "RESOURCE"
    PROJECT = "PROJECT"


class LearningItem(Base):
    """Learning resources, certifications, and project ideas scraped from official sources"""
    __tablename__ = "learning_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Item classification
    item_type: Mapped[LearningItemType] = mapped_column(Enum(LearningItemType), nullable=False, index=True)
    
    # Core content
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    provider: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False, index=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Categorization
    tags: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)  # e.g., ["aws", "cloud", "beginner"]
    level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # beginner, intermediate, advanced
    
    # Practical info
    cost: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # free, paid, freemium
    duration: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # e.g., "3 months", "40 hours"
    
    # Quality signals
    popularity_signals: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # stars, forks, enrollments, etc.
    
    # Source tracking
    source_domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    
    # Timestamps
    last_verified_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    
    def __repr__(self):
        return f"<LearningItem(id={self.id}, type={self.item_type}, title={self.title[:50]}...)>"


class JobEvaluation(Base):
    __tablename__ = "job_evaluations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_application_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("job_applications.id", ondelete="SET NULL"), nullable=True)
    job_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    job_title: Mapped[str] = mapped_column(String(500))
    company: Mapped[str] = mapped_column(String(500))
    jd_text: Mapped[str] = mapped_column(Text)
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    ats_score: Mapped[int] = mapped_column(Integer, default=0)
    archetype: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    block_a: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_b: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_c: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_d: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_e: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_f: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    block_g: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", backref="evaluations")
    job_application: Mapped[Optional["JobApplication"]] = relationship("JobApplication", backref="evaluation")
    stories: Mapped[List["UserStory"]] = relationship("UserStory", back_populates="source_evaluation", cascade="all, delete-orphan")


class UserStory(Base):
    __tablename__ = "user_stories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    source_evaluation_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("job_evaluations.id", ondelete="SET NULL"), nullable=True)
    situation: Mapped[str] = mapped_column(Text)
    task: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    result: Mapped[str] = mapped_column(Text)
    reflection: Mapped[str] = mapped_column(Text, default="")
    tags: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, onupdate=func.now(), nullable=True)

    user: Mapped["User"] = relationship("User", backref="stories")
    source_evaluation: Mapped[Optional["JobEvaluation"]] = relationship("JobEvaluation", back_populates="stories")


class CompanyIntel(Base):
    __tablename__ = "company_intel"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_name: Mapped[str] = mapped_column(String(500), index=True)
    process_overview: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    common_questions: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    culture_signals: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    known_quirks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sources: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class PipelineItem(Base):
    __tablename__ = "pipeline_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    jd_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    company_name: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    role_title: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="manual")
    status: Mapped[str] = mapped_column(Enum(PipelineStatus), default=PipelineStatus.PENDING)
    evaluation_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("job_evaluations.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", backref="pipeline_items")
    evaluation: Mapped[Optional["JobEvaluation"]] = relationship("JobEvaluation", backref="pipeline_item")


class FollowUp(Base):
    __tablename__ = "follow_ups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_application_id: Mapped[str] = mapped_column(String(36), ForeignKey("job_applications.id", ondelete="CASCADE"))
    follow_up_type: Mapped[str] = mapped_column(Enum(FollowUpType), default=FollowUpType.POST_APPLY)
    due_date: Mapped[date] = mapped_column(Date)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", backref="follow_ups")
    job_application: Mapped["JobApplication"] = relationship("JobApplication", backref="follow_ups")


class TrackedCompany(Base):
    __tablename__ = "tracked_companies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(500), unique=True)
    careers_url: Mapped[str] = mapped_column(String(2048))
    ats_type: Mapped[str] = mapped_column(Enum(ATSType), default=ATSType.UNKNOWN)
    api_endpoint: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class ScanHistory(Base):
    __tablename__ = "scan_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("tracked_companies.id", ondelete="CASCADE"))
    url_hash: Mapped[str] = mapped_column(String(64), index=True)
    job_title: Mapped[str] = mapped_column(String(500))
    scanned_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", backref="scan_history")
    company: Mapped["TrackedCompany"] = relationship("TrackedCompany", backref="scan_history")


class GeneratedResume(Base):
    """Tracks every resume uploaded or generated by the user, stored in Supabase Storage"""
    __tablename__ = "generated_resumes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_type: Mapped[str] = mapped_column(String(20), nullable=False)  # 'original' | 'enhanced'
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="generated_resumes")

    def __repr__(self):
        return f"<GeneratedResume(id={self.id}, type={self.resume_type}, user_id={self.user_id})>"


class ContactMessage(Base):
    """Contact form submissions from the landing page"""
    __tablename__ = "contact_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


# Indexes for performance
Index("idx_user_job_searches_user_id", UserJobSearch.user_id)
Index("idx_activities_user_created", ActivityLog.user_id, ActivityLog.created_at.desc())
Index("idx_job_applications_user_status", JobApplication.user_id, JobApplication.status)
Index("idx_job_applications_user_applied", JobApplication.user_id, JobApplication.applied_at.desc())
Index("idx_ai_insights_user_unread", AIInsight.user_id, AIInsight.is_read, AIInsight.priority)
Index("idx_learning_items_type_provider", LearningItem.item_type, LearningItem.provider)
Index("idx_learning_items_tags", LearningItem.tags)  # SQLite/PostgreSQL JSON indexing
Index("idx_learning_items_level", LearningItem.level)
