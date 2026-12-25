"""
Dashboard API Routes
Provides endpoints for the comprehensive dashboard features
"""
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.database import get_db
from app.db import models
from app.db.crud import (
    UserCRUD, ResumeVersionCRUD, JobApplicationCRUD,
    ActivityLogCRUD, DashboardMetricCRUD, AIInsightCRUD,
    UserStreakCRUD, WeeklyGoalCRUD, UserJobSearchCRUD,
    UserSettingsCRUD, GeneratedResumeCRUD
)
from app.services.storage_service import get_signed_url
from app.routes.auth import require_user, get_current_user
from app.utils.authz import verify_resume_ownership

router = APIRouter()
settings = get_settings()
logger = logging.getLogger(__name__)

# Handlers here are plain `def` on purpose: they do blocking DB/storage work, so
# FastAPI must run them in its threadpool instead of stalling the event loop.


# Pydantic Models
class ActionItem(BaseModel):
    priority: int
    title: str
    context: str
    cta: str


class ChecklistItem(BaseModel):
    label: str
    completed: bool
    impact: str


class ResumeVersionResponse(BaseModel):
    id: str
    name: str
    jobTarget: Optional[str]
    createdAt: str
    tag: Optional[str] = None


class FunnelStage(BaseModel):
    name: str
    count: int
    trend: str
    trendValue: int
    conversion: Optional[int] = None


class FunnelData(BaseModel):
    stages: List[FunnelStage]
    insights: str


class AIInsightResponse(BaseModel):
    type: str
    icon: str
    message: str


class SkillDimension(BaseModel):
    dimension: str
    userScore: int
    marketDemand: int


class ActivityItem(BaseModel):
    id: str
    type: str
    title: str
    timestamp: str


class StreakData(BaseModel):
    days: int
    isActive: bool


class WeeklyGoalResponse(BaseModel):
    target: int
    current: int
    label: str


class DashboardSummaryResponse(BaseModel):
    stats: dict
    actions: List[ActionItem]
    checklist: List[ChecklistItem]
    versions: List[ResumeVersionResponse]
    funnel: FunnelData
    insights: List[AIInsightResponse]
    skills: List[SkillDimension]
    activities: List[ActivityItem]
    streak: StreakData
    weeklyGoal: WeeklyGoalResponse


class CreateResumeVersionRequest(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    resume_id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=200)
    job_target: Optional[str] = Field(None, max_length=200)
    company_target: Optional[str] = Field(None, max_length=200)
    tag: Optional[str] = Field(None, pattern=r'^(CURRENT|FAVORITE|ARCHIVED|DRAFT|current|favorite|archived|draft)$')


class CreateJobApplicationRequest(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    company: str = Field(..., max_length=200)
    position: str = Field(..., max_length=200)
    location: Optional[str] = Field(None, max_length=200)
    job_url: Optional[str] = Field(None, max_length=500)
    resume_version_id: Optional[str] = Field(None, max_length=100)


class UpdateApplicationStatusRequest(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    
    status: str = Field(..., pattern=r'^(APPLIED|SCREENING|INTERVIEW|OFFER|REJECTED|WITHDRAWN|applied|screening|interview|offer|rejected|withdrawn)$')


# Helper functions
def get_empty_data():
    """Return empty/default data for new users without job search history"""
    return {
        "actions": [
            ActionItem(
                priority=1,
                title="Upload your resume to get started",
                context="Start by uploading your resume to discover matching jobs.",
                cta="Upload Resume →",
            ),
            ActionItem(
                priority=2,
                title="Find jobs suitable for you",
                context="Search for jobs that match your skills and experience.",
                cta="Find Jobs →",
            ),
            ActionItem(
                priority=3,
                title="Complete your profile",
                context="Add more details to get better job recommendations.",
                cta="Update Profile →",
            ),
        ],
        "checklist": [
            ChecklistItem(label="Upload your resume", completed=False, impact="High"),
            ChecklistItem(label="Search for matching jobs", completed=False, impact="High"),
            ChecklistItem(label="Add your key skills", completed=False, impact="Medium"),
            ChecklistItem(label="Set your job preferences", completed=False, impact="Medium"),
            ChecklistItem(label="Complete resume review", completed=False, impact="High"),
            ChecklistItem(label="Apply to your first job", completed=False, impact="High"),
            ChecklistItem(label="Track your applications", completed=False, impact="Low"),
        ],
        "skills": [
            SkillDimension(dimension="Technical Skills", userScore=0, marketDemand=90),
            SkillDimension(dimension="Leadership", userScore=0, marketDemand=70),
            SkillDimension(dimension="Communication", userScore=0, marketDemand=85),
            SkillDimension(dimension="Project Management", userScore=0, marketDemand=75),
            SkillDimension(dimension="Domain Expertise", userScore=0, marketDemand=80),
        ],
    }


def build_funnel_data(db: Session, user_id: str) -> FunnelData:
    """Build funnel data from job applications"""
    stats = JobApplicationCRUD.get_funnel_stats(db, user_id)
    
    applied = stats.get("APPLIED", 0) + stats.get("SCREENING", 0) + stats.get("INTERVIEW", 0) + stats.get("OFFER", 0)
    screened = stats.get("SCREENING", 0) + stats.get("INTERVIEW", 0) + stats.get("OFFER", 0)
    interview = stats.get("INTERVIEW", 0) + stats.get("OFFER", 0)
    offer = stats.get("OFFER", 0)
    
    stages = [
        FunnelStage(name="Applied", count=applied, trend="up", trendValue=3),
        FunnelStage(name="Screened", count=screened, trend="stable", trendValue=0,
                   conversion=int((screened/applied*100)) if applied > 0 else 0),
        FunnelStage(name="Interview", count=interview, trend="up", trendValue=1,
                   conversion=int((interview/screened*100)) if screened > 0 else 0),
        FunnelStage(name="Offer", count=offer, trend="stable", trendValue=0,
                   conversion=int((offer/interview*100)) if interview > 0 else 0),
    ]
    
    insights = "Your conversion rate is above average" if applied > 0 else "Start applying to track your funnel"
    
    return FunnelData(stages=stages, insights=insights)


def build_personalized_actions(job_search: Optional[models.UserJobSearch], default_actions: List[ActionItem]) -> List[ActionItem]:
    """Build personalized actions based on user's job search data"""
    if not job_search or not job_search.latest_jobs:
        return default_actions
    
    actions = []
    job_title = job_search.job_title or "your target role"
    
    # Action 1: Tailor for top matching job if available
    if job_search.latest_jobs and len(job_search.latest_jobs) > 0:
        top_job = job_search.latest_jobs[0]
        actions.append(ActionItem(
            priority=1,
            title=f"Tailor for {top_job.get('company', 'top company')} {top_job.get('title', 'role')}",
            context=f"Your profile matches this role at {top_job.get('matchScore', 70)}%. With tailoring, you could reach {min(95, (top_job.get('matchScore', 70) or 70) + 20)}%.",
            cta="Tailor Now →",
        ))
    
    # Action 2: Apply to more jobs based on search results
    total_jobs = job_search.total_jobs_found or 0
    if total_jobs > 0:
        actions.append(ActionItem(
            priority=2,
            title=f"Apply to {min(3, total_jobs)} more jobs this week",
            context=f"We found {total_jobs} matching jobs for {job_title}. Keep the momentum going!",
            cta="View Jobs →",
        ))
    
    # Action 3: Add missing skills from job search
    if job_search.key_skills:
        # Pick a skill that's commonly required but user might not have
        suggested_skill = job_search.key_skills[-1] if len(job_search.key_skills) > 3 else "Cloud Technologies"
        actions.append(ActionItem(
            priority=3,
            title=f"Add '{suggested_skill}' to your skills",
            context=f"This skill appears frequently in {job_title} job postings.",
            cta="Update Resume →",
        ))
    
    # Fill with defaults if we don't have enough personalized actions
    while len(actions) < 3 and len(default_actions) > len(actions):
        actions.append(default_actions[len(actions)])
    
    return actions[:3]


def build_personalized_skills(job_search: Optional[models.UserJobSearch], default_skills: List[SkillDimension]) -> List[SkillDimension]:
    """Build personalized skills analysis based on user's job search data"""
    if not job_search or not job_search.key_skills:
        return default_skills
    
    # Create skill dimensions based on user's actual skills from job search
    skills = []
    key_skills = job_search.key_skills or []
    
    # Technical Skills - based on number of technical skills found
    tech_score = min(100, 50 + len(key_skills) * 5)
    skills.append(SkillDimension(
        dimension="Technical Skills",
        userScore=tech_score,
        marketDemand=90
    ))
    
    # Domain Expertise - based on industry match
    industry = job_search.industry or "Technology"
    domain_score = 65 if industry == "Technology" else 55
    skills.append(SkillDimension(
        dimension="Domain Expertise",
        userScore=domain_score,
        marketDemand=80
    ))
    
    # Communication - default with slight variation based on skill level
    skill_level = job_search.skill_level or "Mid-Level/Specialist"
    comm_score = (55 if skill_level in ("Intern/Trainee",)
                  else 65 if skill_level in ("Junior/Associate", "Entry-level")
                  else 75 if skill_level in ("Mid-Level/Specialist", "Mid-level")
                  else 85)
    skills.append(SkillDimension(
        dimension="Communication",
        userScore=comm_score,
        marketDemand=85
    ))
    
    # Leadership - based on years of experience
    years = job_search.years_experience or 0
    lead_score = min(100, 40 + years * 8)
    skills.append(SkillDimension(
        dimension="Leadership",
        userScore=lead_score,
        marketDemand=70
    ))
    
    # Project Management - based on skill level
    pm_score = (45 if skill_level in ("Intern/Trainee",)
                else 55 if skill_level in ("Junior/Associate", "Entry-level")
                else 72 if skill_level in ("Mid-Level/Specialist", "Mid-level")
                else 88)
    skills.append(SkillDimension(
        dimension="Project Management",
        userScore=pm_score,
        marketDemand=75
    ))
    
    return skills


def build_personalized_checklist(
    job_search: Optional[models.UserJobSearch], 
    default_checklist: List[ChecklistItem],
    user_settings: Optional[models.UserSettings] = None
) -> List[ChecklistItem]:
    """Build personalized checklist based on user's job search data and saved state"""
    checklist = []
    
    if not job_search:
        checklist = default_checklist
    else:
        job_title = job_search.job_title or "your target role"
        
        # Add personalized items based on job search
        checklist.append(ChecklistItem(
            label=f"Add {job_title} keywords to resume",
            completed=False,
            impact="High"
        ))
        
        # Check if user has key skills from job search
        if job_search.key_skills and len(job_search.key_skills) < 5:
            checklist.append(ChecklistItem(
                label=f"Add more skills (found {len(job_search.key_skills)} in your profile)",
                completed=False,
                impact="High"
            ))
        else:
            checklist.append(ChecklistItem(
                label="Skills section looks good",
                completed=True,
                impact="Medium"
            ))
        
        # Add standard items
        checklist.extend([
            ChecklistItem(label="Add measurable results", completed=False, impact="High"),
            ChecklistItem(label="Include relevant keywords", completed=False, impact="Medium"),
            ChecklistItem(label="Update contact info", completed=True, impact="Low"),
            ChecklistItem(label="Add project descriptions", completed=False, impact="Medium"),
            ChecklistItem(label="Quantify achievements", completed=False, impact="High"),
        ])
        
        checklist = checklist[:7]  # Limit to 7 items

    # Apply saved state
    if user_settings and user_settings.checklist_state:
        for idx, item in enumerate(checklist):
            str_idx = str(idx)
            if str_idx in user_settings.checklist_state:
                item.completed = user_settings.checklist_state[str_idx]
                
    return checklist


# API Endpoints

@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """
    Get complete dashboard summary data
    Returns all data needed for the dashboard in a single request
    """
    try:
        # Get or create dashboard metrics
        metrics = DashboardMetricCRUD.get_or_create(db, current_user.id)
        
        # Get resume versions
        versions = ResumeVersionCRUD.get_by_user(db, current_user.id)
        version_responses = [
            ResumeVersionResponse(
                id=v.id,
                name=v.name,
                jobTarget=v.job_target,
                createdAt=v.created_at.isoformat() if v.created_at else datetime.now().isoformat(),
                tag=v.tag.value if v.tag else None
            )
            for v in versions[:5]  # Limit to 5 most recent
        ]
        
        # If no versions, add demo versions
        if not version_responses:
            version_responses = [
                ResumeVersionResponse(
                    id="demo-v1",
                    name="Base Resume",
                    jobTarget="General Software Engineer",
                    createdAt=(datetime.now() - timedelta(days=30)).isoformat(),
                    tag="archived",
                ),
                ResumeVersionResponse(
                    id="demo-v2",
                    name="v2 — Google Version",
                    jobTarget="Senior Dev at Google",
                    createdAt=(datetime.now() - timedelta(days=14)).isoformat(),
                    tag="favorite",
                ),
                ResumeVersionResponse(
                    id="demo-v3",
                    name="v3 — Meta Version",
                    jobTarget="Senior Dev at Meta",
                    createdAt=(datetime.now() - timedelta(days=2)).isoformat(),
                    tag="current",
                ),
            ]
        
        # Get activities
        activities = ActivityLogCRUD.get_by_user(db, current_user.id, limit=10)
        activity_responses = [
            ActivityItem(
                id=a.id,
                type=a.activity_type.value,
                title=a.title,
                timestamp=a.created_at.isoformat() if a.created_at else datetime.now().isoformat()
            )
            for a in activities
        ]
        
        # If no activities, add demo activities
        if not activity_responses:
            activity_responses = [
                ActivityItem(
                    id="demo-1",
                    type="resume_tailored",
                    title="Tailored resume for Senior Dev at Meta",
                    timestamp=(datetime.now() - timedelta(hours=2)).isoformat(),
                ),
                ActivityItem(
                    id="demo-2",
                    type="job_applied",
                    title="Applied to 3 jobs",
                    timestamp=(datetime.now() - timedelta(hours=5)).isoformat(),
                ),
                ActivityItem(
                    id="demo-3",
                    type="review_completed",
                    title="Completed resume review",
                    timestamp=(datetime.now() - timedelta(days=1)).isoformat(),
                ),
            ]
        
        # Get streak
        streak = UserStreakCRUD.get_or_create(db, current_user.id)
        
        # Get weekly goal
        weekly_goal = WeeklyGoalCRUD.get_or_create(db, current_user.id)
        
        # Get AI insights
        insights = AIInsightCRUD.get_by_user(db, current_user.id, limit=5)
        insight_responses = [
            AIInsightResponse(
                type=i.insight_type.value,
                icon=i.icon,
                message=i.message
            )
            for i in insights
        ]
        
        # If no insights, add demo insights
        if not insight_responses:
            insight_responses = [
                AIInsightResponse(
                    type="tip",
                    icon="💡",
                    message="Your technical skills section is strong, but you're missing leadership examples. Consider adding a team lead project.",
                ),
                AIInsightResponse(
                    type="insight",
                    icon="📊",
                    message="Your resume performs 23% better for 'Senior' roles than 'Staff' roles. Consider targeting Senior positions first.",
                ),
            ]
        
        # Get user settings for checklist state
        user_settings = UserSettingsCRUD.get_or_create(db, current_user.id)
        
        # Get user's job search data for personalized recommendations
        job_search = UserJobSearchCRUD.get_by_user(db, current_user.id)
        
        # Use empty data for new users, personalized data for users with job search history
        if job_search and job_search.latest_jobs:
            # User has job search data - use personalized content
            base_data = {
                "actions": [],
                "checklist": [],
                "skills": [],
            }
            actions = build_personalized_actions(job_search, base_data["actions"])
            skills = build_personalized_skills(job_search, base_data["skills"])
            checklist = build_personalized_checklist(job_search, base_data["checklist"], user_settings)
        else:
            # New user without job search - use empty/getting started state
            empty_data = get_empty_data()
            actions = empty_data["actions"]
            skills = empty_data["skills"]
            # Apply saved state to empty/default checklist
            checklist = build_personalized_checklist(None, empty_data["checklist"], user_settings)
        
        return DashboardSummaryResponse(
            stats={
                "resumesGenerated": metrics.resumes_generated,
                "coverLettersGenerated": metrics.cover_letters_generated,
                "reviewsDone": metrics.reviews_done,
                "applicationsSubmitted": metrics.applications_submitted,
                "interviewsLanded": metrics.interviews_landed,
                "successRate": metrics.success_rate,
            },
            actions=actions,
            checklist=checklist,
            versions=version_responses,
            funnel=build_funnel_data(db, current_user.id),
            insights=insight_responses,
            skills=skills,
            activities=activity_responses,
            streak=StreakData(
                days=streak.current_streak,
                isActive=streak.is_active
            ),
            weeklyGoal=WeeklyGoalResponse(
                target=weekly_goal.target,
                current=weekly_goal.current,
                label=weekly_goal.label
            ),
        )
    except Exception as e:
        logger.error("Failed to get dashboard summary: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve dashboard summary.")


@router.get("/user-documents")
def get_user_documents(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Get user's generated resumes (original uploads and enhanced PDFs)"""
    try:
        records = GeneratedResumeCRUD.get_by_user(db, current_user.id)
        documents = []
        for r in records:
            try:
                signed_url = get_signed_url(r.storage_path, expires_in=3600)
            except Exception:
                signed_url = None
            documents.append({
                "id": r.id,
                "name": r.display_name,
                "type": r.resume_type,
                "filePath": signed_url,
                "originalFilename": r.original_filename,
                "createdAt": r.created_at.isoformat() if r.created_at else None,
            })
        return {"documents": documents}
    except Exception as e:
        logger.error("Failed to get user documents: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve documents.")


@router.get("/actions")
def get_actions(
    current_user: models.User = Depends(require_user)
):
    """Get prioritized next actions"""
    try:
        demo = get_demo_data()
        return {"actions": [action.dict() for action in demo["actions"]]}
    except Exception as e:
        logger.error("Failed to get actions: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve actions.")


@router.get("/versions", response_model=List[ResumeVersionResponse])
def get_resume_versions(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Get all resume versions for the user"""
    try:
        versions = ResumeVersionCRUD.get_by_user(db, current_user.id)
        return [
            ResumeVersionResponse(
                id=v.id,
                name=v.name,
                jobTarget=v.job_target,
                createdAt=v.created_at.isoformat() if v.created_at else datetime.now().isoformat(),
                tag=v.tag.value if v.tag else None
            )
            for v in versions
        ]
    except Exception as e:
        logger.error("Failed to get resume versions: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve resume versions.")


@router.post("/versions")
def create_resume_version(
    request: CreateResumeVersionRequest,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Create a new resume version"""
    try:
        # Verify ownership of the parent resume (prevents IDOR)
        verify_resume_ownership(request.resume_id, current_user.id, db)
        
        version_data = {
            "resume_id": request.resume_id,
            "name": request.name,
            "job_target": request.job_target,
            "company_target": request.company_target,
            "tag": request.tag,
        }
        version = ResumeVersionCRUD.create(db, version_data)
        
        # Log activity
        ActivityLogCRUD.create(db, {
            "user_id": current_user.id,
            "activity_type": models.ActivityType.RESUME_CREATED,
            "title": f"Created resume version: {request.name}",
            "resume_id": request.resume_id,
        })
        
        # Update dashboard metrics
        DashboardMetricCRUD.recalculate_stats(db, current_user.id)
        
        return {
            "id": version.id,
            "message": "Resume version created successfully"
        }
    except Exception as e:
        logger.error("Failed to create resume version: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create resume version.")


@router.get("/applications")
def get_job_applications(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
    status: Optional[str] = None
):
    """Get all job applications for the user"""
    try:
        app_status = models.ApplicationStatus(status.upper()) if status else None
        applications = JobApplicationCRUD.get_by_user(db, current_user.id, app_status)
        return {
            "applications": [
                {
                    "id": app.id,
                    "company": app.company,
                    "position": app.position,
                    "location": app.location,
                    "status": app.status.value,
                    "applied_at": app.applied_at.isoformat() if app.applied_at else None,
                    "resume_version_id": app.resume_version_id,
                }
                for app in applications
            ]
        }
    except Exception as e:
        logger.error("Failed to get job applications: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve job applications.")


@router.post("/applications")
def create_job_application(
    request: CreateJobApplicationRequest,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Create a new job application"""
    try:
        application_data = {
            "user_id": current_user.id,
            "company": request.company,
            "position": request.position,
            "location": request.location,
            "job_url": request.job_url,
            "resume_version_id": request.resume_version_id,
        }
        application = JobApplicationCRUD.create(db, application_data)
        
        # Log activity
        ActivityLogCRUD.create(db, {
            "user_id": current_user.id,
            "activity_type": models.ActivityType.JOB_APPLIED,
            "title": f"Applied to {request.company} - {request.position}",
            "job_application_id": application.id,
        })
        
        # Update streak
        UserStreakCRUD.update_streak(db, current_user.id)
        
        # Update weekly goal
        WeeklyGoalCRUD.increment_progress(db, current_user.id)
        
        # Update dashboard metrics
        DashboardMetricCRUD.recalculate_stats(db, current_user.id)
        
        return {
            "id": application.id,
            "message": "Job application created successfully"
        }
    except Exception as e:
        logger.error("Failed to create job application: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create job application.")


@router.patch("/applications/{application_id}")
def update_application_status(
    application_id: str,
    request: UpdateApplicationStatusRequest,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Update job application status"""
    try:
        application = JobApplicationCRUD.get_by_id(db, application_id)
        if not application or application.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Application not found")
        
        new_status = models.ApplicationStatus(request.status.upper())
        update_data = {"status": new_status}
        
        # Update timestamp based on status
        now = datetime.utcnow()
        if new_status == models.ApplicationStatus.INTERVIEW:
            update_data["interview_at"] = now
        elif new_status == models.ApplicationStatus.OFFER:
            update_data["offer_at"] = now
        elif new_status == models.ApplicationStatus.REJECTED:
            update_data["rejected_at"] = now
        
        JobApplicationCRUD.update(db, application, update_data)
        
        # Update dashboard metrics
        DashboardMetricCRUD.recalculate_stats(db, current_user.id)
        
        return {"message": "Application status updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update application status: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update application status.")


@router.get("/funnel")
def get_application_funnel(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Get job application funnel data"""
    try:
        return build_funnel_data(db, current_user.id)
    except Exception as e:
        logger.error("Failed to get application funnel: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve application funnel.")


@router.get("/activities")
def get_recent_activities(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
    limit: int = 10
):
    """Get recent user activities"""
    try:
        activities = ActivityLogCRUD.get_by_user(db, current_user.id, limit=limit)
        return {
            "activities": [
                {
                    "id": a.id,
                    "type": a.activity_type.value,
                    "title": a.title,
                    "timestamp": a.created_at.isoformat() if a.created_at else None,
                }
                for a in activities
            ]
        }
    except Exception as e:
        logger.error("Failed to get recent activities: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve recent activities.")


@router.get("/insights")
def get_ai_insights(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
    unread_only: bool = False
):
    """Get AI-generated insights"""
    try:
        insights = AIInsightCRUD.get_by_user(db, current_user.id, unread_only=unread_only)
        return {
            "insights": [
                {
                    "id": i.id,
                    "type": i.insight_type.value,
                    "icon": i.icon,
                    "message": i.message,
                    "is_read": i.is_read,
                    "created_at": i.created_at.isoformat() if i.created_at else None,
                }
                for i in insights
            ]
        }
    except Exception as e:
        logger.error("Failed to get AI insights: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve AI insights.")


@router.post("/insights/{insight_id}/read")
def mark_insight_read(
    insight_id: str,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Mark an insight as read"""
    try:
        insight = AIInsightCRUD.get_by_id(db, insight_id)
        if not insight or insight.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Insight not found")
        
        AIInsightCRUD.mark_as_read(db, insight)
        return {"message": "Insight marked as read"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to mark insight as read: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update insight.")


@router.post("/checklist/{item_index}")
def update_checklist_item(
    item_index: str,
    completed: bool,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Save the completion state of a dashboard checklist item"""
    try:
        UserSettingsCRUD.update_checklist_item(db, current_user.id, item_index, completed)
        return {"success": True, "message": "Checklist state saved"}
    except Exception as e:
        logger.error(f"Failed to update checklist item {item_index}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to save checklist state.")


@router.get("/streak")
def get_user_streak(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Get user activity streak"""
    try:
        streak = UserStreakCRUD.get_or_create(db, current_user.id)
        return {
            "days": streak.current_streak,
            "isActive": streak.is_active,
            "longestStreak": streak.longest_streak,
        }
    except Exception as e:
        logger.error("Failed to get user streak: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve streak data.")


@router.get("/weekly-goal")
def get_weekly_goal(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Get weekly goal progress"""
    try:
        goal = WeeklyGoalCRUD.get_or_create(db, current_user.id)
        return {
            "target": goal.target,
            "current": goal.current,
            "label": goal.label,
        }
    except Exception as e:
        logger.error("Failed to get weekly goal: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve weekly goal.")


@router.get("/suitable-jobs")
def get_suitable_jobs(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
    limit: int = 5
):
    """Get user's suitable jobs from their latest job search"""
    try:
        job_search = UserJobSearchCRUD.get_by_user(db, current_user.id)
        
        if not job_search or not job_search.latest_jobs:
            return {"jobs": []}
        
        # Return top jobs sorted by interview probability
        jobs = job_search.latest_jobs
        top_jobs = sorted(
            jobs,
            key=lambda x: x.get('interviewProbability', 0),
            reverse=True
        )[:limit]
        
        return {
            "jobs": [
                {
                    "id": job.get('id'),
                    "title": job.get('title'),
                    "company": job.get('company'),
                    "location": job.get('location'),
                    "interviewProbability": job.get('interviewProbability'),
                    "sourceUrl": job.get('sourceUrl'),
                    "applyUrl": job.get('applyUrl'),
                }
                for job in top_jobs
            ]
        }
    except Exception as e:
        logger.error("Failed to get suitable jobs: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve suitable jobs.")


@router.get("/resume-rating")
def get_resume_rating(
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Get user's latest stored resume rating results"""
    try:
        data = DashboardMetricCRUD.get_rating(db, current_user.id)
        if not data or not data.get("latest_rating"):
            return {"latest_rating": None, "rating_history": []}
        return data
    except Exception as e:
        logger.error("Failed to get resume rating: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve resume rating.")


@router.post("/resume-rating")
def save_resume_rating(
    body: dict,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Save user's latest resume rating results to DB"""
    try:
        if not body:
            raise HTTPException(status_code=400, detail="Request body is required.")
        DashboardMetricCRUD.save_rating(db, current_user.id, body)
        return {"success": True, "message": "Resume rating saved."}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to save resume rating: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to save resume rating.")


@router.get("/user-documents/{doc_id}/download")
def download_user_document(
    doc_id: str,
    current_user: models.User = Depends(require_user),
    db: Session = Depends(get_db)
):
    """Get a signed download URL for a specific generated resume document"""
    try:
        records = GeneratedResumeCRUD.get_by_user(db, current_user.id)
        doc = next((r for r in records if r.id == doc_id), None)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        
        signed_url = get_signed_url(doc.storage_path, expires_in=3600)
        return {"download_url": signed_url}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get download URL: %s", type(e).__name__, exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate download URL.")
