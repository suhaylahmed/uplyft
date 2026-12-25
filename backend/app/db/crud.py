"""
CRUD operations for database models
"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, func, and_

from app.db import models


# User CRUD
class UserCRUD:
    @staticmethod
    def get_by_id(db: Session, user_id: str) -> Optional[models.User]:
        return db.query(models.User).filter(models.User.id == user_id).first()

    @staticmethod
    def get_by_email(db: Session, email: str) -> Optional[models.User]:
        return db.query(models.User).filter(models.User.email == email).first()

    @staticmethod
    def get_by_google_id(db: Session, google_id: str) -> Optional[models.User]:
        return db.query(models.User).filter(models.User.google_id == google_id).first()

    @staticmethod
    def create(db: Session, user_data: Dict[str, Any]) -> models.User:
        user = models.User(**user_data)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update(db: Session, user: models.User, update_data: Dict[str, Any]) -> models.User:
        for key, value in update_data.items():
            setattr(user, key, value)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_last_login(db: Session, user: models.User) -> models.User:
        user.last_login_at = datetime.utcnow()
        db.commit()
        return user


# UserSettings CRUD
class UserSettingsCRUD:
    @staticmethod
    def get_by_user_id(db: Session, user_id: str) -> Optional[models.UserSettings]:
        return db.query(models.UserSettings).filter(models.UserSettings.user_id == user_id).first()

    @staticmethod
    def get_or_create(db: Session, user_id: str) -> models.UserSettings:
        settings = db.query(models.UserSettings).filter(models.UserSettings.user_id == user_id).first()
        if not settings:
            settings = models.UserSettings(user_id=user_id, checklist_state={})
            db.add(settings)
            db.commit()
            db.refresh(settings)
        return settings

    @staticmethod
    def update_checklist_item(db: Session, user_id: str, item_index: str, completed: bool) -> models.UserSettings:
        settings = UserSettingsCRUD.get_or_create(db, user_id)
        
        # Initialize dictionary if None
        if settings.checklist_state is None:
            settings.checklist_state = {}
            
        # Create a new dict to ensure SQLAlchemy detects the change to the JSON column
        new_state = dict(settings.checklist_state)
        new_state[str(item_index)] = completed
        
        settings.checklist_state = new_state
        db.commit()
        db.refresh(settings)
        return settings


# Session CRUD
class SessionCRUD:
    @staticmethod
    def get_by_token(db: Session, token: str) -> Optional[models.UserSession]:
        # Load the user in the same round trip: every authenticated request needs it
        return db.query(models.UserSession).options(
            joinedload(models.UserSession.user)
        ).filter(
            models.UserSession.token == token,
            models.UserSession.is_active == True,
            models.UserSession.expires_at > datetime.utcnow()
        ).first()

    @staticmethod
    def create(db: Session, user_id: str, token: str, expires_at: datetime, 
               device_info: str = None, ip_address: str = None) -> models.UserSession:
        session = models.UserSession(
            user_id=user_id,
            token=token,
            expires_at=expires_at,
            device_info=device_info,
            ip_address=ip_address
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    @staticmethod
    def deactivate(db: Session, session: models.UserSession) -> None:
        session.is_active = False
        db.commit()

    @staticmethod
    def deactivate_all_for_user(db: Session, user_id: str) -> None:
        db.query(models.UserSession).filter(
            models.UserSession.user_id == user_id
        ).update({"is_active": False})
        db.commit()

    @staticmethod
    def delete_by_token(db: Session, token: str) -> None:
        db.query(models.UserSession).filter(
            models.UserSession.token == token
        ).delete()
        db.commit()


# Resume CRUD
class ResumeCRUD:
    @staticmethod
    def get_by_id(db: Session, resume_id: str) -> Optional[models.Resume]:
        return db.query(models.Resume).filter(models.Resume.id == resume_id).first()

    @staticmethod
    def get_by_user(db: Session, user_id: str) -> List[models.Resume]:
        return db.query(models.Resume).filter(
            models.Resume.user_id == user_id
        ).order_by(desc(models.Resume.updated_at)).all()

    @staticmethod
    def get_base_resume(db: Session, user_id: str) -> Optional[models.Resume]:
        return db.query(models.Resume).filter(
            and_(
                models.Resume.user_id == user_id,
                models.Resume.is_base_resume == True
            )
        ).first()

    @staticmethod
    def create(db: Session, resume_data: Dict[str, Any]) -> models.Resume:
        resume = models.Resume(**resume_data)
        db.add(resume)
        db.commit()
        db.refresh(resume)
        return resume

    @staticmethod
    def update(db: Session, resume: models.Resume, update_data: Dict[str, Any]) -> models.Resume:
        for key, value in update_data.items():
            setattr(resume, key, value)
        db.commit()
        db.refresh(resume)
        return resume

    @staticmethod
    def delete(db: Session, resume: models.Resume) -> None:
        db.delete(resume)
        db.commit()


# ResumeVersion CRUD
class ResumeVersionCRUD:
    @staticmethod
    def get_by_id(db: Session, version_id: str) -> Optional[models.ResumeVersion]:
        return db.query(models.ResumeVersion).filter(models.ResumeVersion.id == version_id).first()

    @staticmethod
    def get_by_resume(db: Session, resume_id: str) -> List[models.ResumeVersion]:
        return db.query(models.ResumeVersion).filter(
            models.ResumeVersion.resume_id == resume_id
        ).order_by(desc(models.ResumeVersion.created_at)).all()

    @staticmethod
    def get_by_user(db: Session, user_id: str) -> List[models.ResumeVersion]:
        return db.query(models.ResumeVersion).join(models.Resume).filter(
            models.Resume.user_id == user_id
        ).order_by(desc(models.ResumeVersion.created_at)).all()

    @staticmethod
    def create(db: Session, version_data: Dict[str, Any]) -> models.ResumeVersion:
        version = models.ResumeVersion(**version_data)
        db.add(version)
        db.commit()
        db.refresh(version)
        return version

    @staticmethod
    def update(db: Session, version: models.ResumeVersion, update_data: Dict[str, Any]) -> models.ResumeVersion:
        for key, value in update_data.items():
            setattr(version, key, value)
        db.commit()
        db.refresh(version)
        return version


# GeneratedResume CRUD
class GeneratedResumeCRUD:
    @staticmethod
    def get_by_user(db: Session, user_id: str) -> List[models.GeneratedResume]:
        return db.query(models.GeneratedResume).filter(
            models.GeneratedResume.user_id == user_id
        ).order_by(desc(models.GeneratedResume.created_at)).all()

    @staticmethod
    def create(db: Session, data: Dict[str, Any]) -> models.GeneratedResume:
        record = models.GeneratedResume(**data)
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def delete(db: Session, record: models.GeneratedResume) -> None:
        db.delete(record)
        db.commit()


# JobApplication CRUD
class JobApplicationCRUD:
    @staticmethod
    def get_by_id(db: Session, application_id: str) -> Optional[models.JobApplication]:
        return db.query(models.JobApplication).filter(models.JobApplication.id == application_id).first()

    @staticmethod
    def get_by_user(db: Session, user_id: str, status: models.ApplicationStatus = None) -> List[models.JobApplication]:
        query = db.query(models.JobApplication).filter(models.JobApplication.user_id == user_id)
        if status:
            query = query.filter(models.JobApplication.status == status)
        return query.order_by(desc(models.JobApplication.applied_at)).all()

    @staticmethod
    def get_funnel_stats(db: Session, user_id: str) -> Dict[str, int]:
        """Get application counts by status for funnel visualization"""
        stats = db.query(
            models.JobApplication.status,
            func.count(models.JobApplication.id)
        ).filter(
            models.JobApplication.user_id == user_id
        ).group_by(models.JobApplication.status).all()
        
        return {status.value: count for status, count in stats}

    @staticmethod
    def create(db: Session, application_data: Dict[str, Any]) -> models.JobApplication:
        application = models.JobApplication(**application_data)
        db.add(application)
        db.commit()
        db.refresh(application)
        return application

    @staticmethod
    def update(db: Session, application: models.JobApplication, update_data: Dict[str, Any]) -> models.JobApplication:
        for key, value in update_data.items():
            setattr(application, key, value)
        db.commit()
        db.refresh(application)
        return application


# ActivityLog CRUD
class ActivityLogCRUD:
    @staticmethod
    def get_by_id(db: Session, activity_id: str) -> Optional[models.ActivityLog]:
        return db.query(models.ActivityLog).filter(models.ActivityLog.id == activity_id).first()

    @staticmethod
    def get_by_user(db: Session, user_id: str, limit: int = 50) -> List[models.ActivityLog]:
        return db.query(models.ActivityLog).filter(
            models.ActivityLog.user_id == user_id
        ).order_by(desc(models.ActivityLog.created_at)).limit(limit).all()

    @staticmethod
    def get_recent(db: Session, user_id: str, days: int = 7) -> List[models.ActivityLog]:
        since = datetime.utcnow() - timedelta(days=days)
        return db.query(models.ActivityLog).filter(
            and_(
                models.ActivityLog.user_id == user_id,
                models.ActivityLog.created_at >= since
            )
        ).order_by(desc(models.ActivityLog.created_at)).all()

    @staticmethod
    def create(db: Session, activity_data: Dict[str, Any]) -> models.ActivityLog:
        activity = models.ActivityLog(**activity_data)
        db.add(activity)
        db.commit()
        db.refresh(activity)
        return activity

    @staticmethod
    def has_activity_today(db: Session, user_id: str) -> bool:
        """Check if user has any activity today (for streak calculation)"""
        today = datetime.utcnow().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        end_of_day = datetime.combine(today, datetime.max.time())
        
        count = db.query(models.ActivityLog).filter(
            and_(
                models.ActivityLog.user_id == user_id,
                models.ActivityLog.created_at >= start_of_day,
                models.ActivityLog.created_at <= end_of_day
            )
        ).count()
        
        return count > 0


# DashboardMetric CRUD
class DashboardMetricCRUD:
    @staticmethod
    def get_by_user(db: Session, user_id: str) -> Optional[models.DashboardMetric]:
        return db.query(models.DashboardMetric).filter(
            models.DashboardMetric.user_id == user_id
        ).first()

    @staticmethod
    def get_or_create(db: Session, user_id: str) -> models.DashboardMetric:
        metric = DashboardMetricCRUD.get_by_user(db, user_id)
        if not metric:
            metric = models.DashboardMetric(user_id=user_id)
            db.add(metric)
            db.commit()
            db.refresh(metric)
        return metric

    @staticmethod
    def update(db: Session, metric: models.DashboardMetric, update_data: Dict[str, Any]) -> models.DashboardMetric:
        for key, value in update_data.items():
            setattr(metric, key, value)
        db.commit()
        db.refresh(metric)
        return metric

    @staticmethod
    def recalculate_stats(db: Session, user_id: str) -> models.DashboardMetric:
        """Recalculate all dashboard stats for a user"""
        metric = DashboardMetricCRUD.get_or_create(db, user_id)
        
        # Count resumes
        metric.resumes_generated = db.query(models.Resume).filter(
            models.Resume.user_id == user_id
        ).count()
        
        # Count resume versions (cover letters generated)
        metric.cover_letters_generated = db.query(models.ResumeVersion).join(models.Resume).filter(
            models.Resume.user_id == user_id
        ).count()
        
        # Count reviews (activity type)
        metric.reviews_done = db.query(models.ActivityLog).filter(
            and_(
                models.ActivityLog.user_id == user_id,
                models.ActivityLog.activity_type == models.ActivityType.REVIEW_COMPLETED
            )
        ).count()
        
        # Count applications
        metric.applications_submitted = db.query(models.JobApplication).filter(
            models.JobApplication.user_id == user_id
        ).count()
        
        # Count interviews
        metric.interviews_landed = db.query(models.JobApplication).filter(
            and_(
                models.JobApplication.user_id == user_id,
                models.JobApplication.status.in_([
                    models.ApplicationStatus.INTERVIEW,
                    models.ApplicationStatus.OFFER
                ])
            )
        ).count()
        
        # Calculate success rate
        if metric.applications_submitted > 0:
            metric.success_rate = int((metric.interviews_landed / metric.applications_submitted) * 100)
        
        db.commit()
        db.refresh(metric)
        return metric

    @staticmethod
    def save_rating(db: Session, user_id: str, rating_data: Dict[str, Any]) -> models.DashboardMetric:
        """Save the latest resume rating results to the database"""
        metric = DashboardMetricCRUD.get_or_create(db, user_id)
        metric.latest_rating = rating_data

        # Append to rating history (keep last 20 entries)
        history = list(metric.rating_history or [])
        overall = rating_data.get("overallScore", 0)
        if overall:
            from datetime import datetime as dt
            last = history[-1] if history else None
            if not last or last.get("score") != overall:
                history.append({
                    "score": overall,
                    "date": dt.utcnow().strftime("%b %d"),
                    "timestamp": int(dt.utcnow().timestamp() * 1000),
                })
                metric.rating_history = history[-20:]

        db.commit()
        db.refresh(metric)
        return metric

    @staticmethod
    def get_rating(db: Session, user_id: str) -> Optional[Dict[str, Any]]:
        """Get the latest resume rating results from the database"""
        metric = DashboardMetricCRUD.get_by_user(db, user_id)
        if not metric:
            return None
        return {
            "latest_rating": metric.latest_rating,
            "rating_history": metric.rating_history or [],
        }


# Skill CRUD
class SkillCRUD:
    @staticmethod
    def get_by_id(db: Session, skill_id: str) -> Optional[models.Skill]:
        return db.query(models.Skill).filter(models.Skill.id == skill_id).first()

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[models.Skill]:
        return db.query(models.Skill).filter(models.Skill.name == name).first()

    @staticmethod
    def get_or_create(db: Session, name: str, category: str = None) -> models.Skill:
        skill = SkillCRUD.get_by_name(db, name)
        if not skill:
            skill = models.Skill(name=name, category=category)
            db.add(skill)
            db.commit()
            db.refresh(skill)
        return skill

    @staticmethod
    def get_all(db: Session, category: str = None) -> List[models.Skill]:
        query = db.query(models.Skill)
        if category:
            query = query.filter(models.Skill.category == category)
        return query.all()


# Keyword CRUD
class KeywordCRUD:
    @staticmethod
    def get_by_id(db: Session, keyword_id: str) -> Optional[models.Keyword]:
        return db.query(models.Keyword).filter(models.Keyword.id == keyword_id).first()

    @staticmethod
    def get_by_word(db: Session, word: str) -> Optional[models.Keyword]:
        return db.query(models.Keyword).filter(models.Keyword.word == word).first()

    @staticmethod
    def get_or_create(db: Session, word: str, category: str = None) -> models.Keyword:
        keyword = KeywordCRUD.get_by_word(db, word)
        if not keyword:
            keyword = models.Keyword(word=word, category=category)
            db.add(keyword)
            db.commit()
            db.refresh(keyword)
        return keyword


# AIInsight CRUD
class AIInsightCRUD:
    @staticmethod
    def get_by_id(db: Session, insight_id: str) -> Optional[models.AIInsight]:
        return db.query(models.AIInsight).filter(models.AIInsight.id == insight_id).first()

    @staticmethod
    def get_by_user(db: Session, user_id: str, unread_only: bool = False, limit: int = 10) -> List[models.AIInsight]:
        query = db.query(models.AIInsight).filter(
            and_(
                models.AIInsight.user_id == user_id,
                models.AIInsight.is_dismissed == False
            )
        )
        if unread_only:
            query = query.filter(models.AIInsight.is_read == False)
        return query.order_by(models.AIInsight.priority, desc(models.AIInsight.created_at)).limit(limit).all()

    @staticmethod
    def create(db: Session, insight_data: Dict[str, Any]) -> models.AIInsight:
        insight = models.AIInsight(**insight_data)
        db.add(insight)
        db.commit()
        db.refresh(insight)
        return insight

    @staticmethod
    def mark_as_read(db: Session, insight: models.AIInsight) -> models.AIInsight:
        insight.is_read = True
        insight.read_at = datetime.utcnow()
        db.commit()
        db.refresh(insight)
        return insight

    @staticmethod
    def dismiss(db: Session, insight: models.AIInsight) -> models.AIInsight:
        insight.is_dismissed = True
        db.commit()
        db.refresh(insight)
        return insight


# UserStreak CRUD
class UserStreakCRUD:
    @staticmethod
    def get_by_user(db: Session, user_id: str) -> Optional[models.UserStreak]:
        return db.query(models.UserStreak).filter(models.UserStreak.user_id == user_id).first()

    @staticmethod
    def get_or_create(db: Session, user_id: str) -> models.UserStreak:
        streak = UserStreakCRUD.get_by_user(db, user_id)
        if not streak:
            streak = models.UserStreak(user_id=user_id)
            db.add(streak)
            db.commit()
            db.refresh(streak)
        return streak

    @staticmethod
    def update_streak(db: Session, user_id: str) -> models.UserStreak:
        """Update user streak based on today's activity"""
        streak = UserStreakCRUD.get_or_create(db, user_id)
        today = datetime.utcnow().date()
        
        # Check if already active today
        if streak.last_active_date and streak.last_active_date.date() == today:
            return streak
        
        # Check if yesterday was active (continue streak)
        yesterday = today - timedelta(days=1)
        if streak.last_active_date and streak.last_active_date.date() == yesterday:
            streak.current_streak += 1
            streak.is_active = True
        else:
            # Start new streak
            streak.current_streak = 1
            streak.is_active = True
            streak.streak_started_at = datetime.utcnow()
        
        # Update longest streak
        if streak.current_streak > streak.longest_streak:
            streak.longest_streak = streak.current_streak
        
        streak.last_active_date = datetime.utcnow()
        db.commit()
        db.refresh(streak)
        return streak


# WeeklyGoal CRUD
class WeeklyGoalCRUD:
    @staticmethod
    def get_by_user(db: Session, user_id: str) -> Optional[models.WeeklyGoal]:
        return db.query(models.WeeklyGoal).filter(models.WeeklyGoal.user_id == user_id).first()

    @staticmethod
    def get_or_create(db: Session, user_id: str) -> models.WeeklyGoal:
        goal = WeeklyGoalCRUD.get_by_user(db, user_id)
        if not goal:
            # Calculate week boundaries
            today = datetime.utcnow().date()
            week_start = today - timedelta(days=today.weekday())  # Monday
            week_end = week_start + timedelta(days=6)  # Sunday
            
            goal = models.WeeklyGoal(
                user_id=user_id,
                week_start=datetime.combine(week_start, datetime.min.time()),
                week_end=datetime.combine(week_end, datetime.max.time())
            )
            db.add(goal)
            db.commit()
            db.refresh(goal)
        return goal

    @staticmethod
    def increment_progress(db: Session, user_id: str, amount: int = 1) -> models.WeeklyGoal:
        goal = WeeklyGoalCRUD.get_or_create(db, user_id)
        goal.current += amount
        db.commit()
        db.refresh(goal)
        return goal


# UserJobSearch CRUD
class UserJobSearchCRUD:
    @staticmethod
    def get_by_user(db: Session, user_id: str) -> Optional[models.UserJobSearch]:
        return db.query(models.UserJobSearch).filter(
            models.UserJobSearch.user_id == user_id
        ).first()

    @staticmethod
    def get_or_create(db: Session, user_id: str) -> models.UserJobSearch:
        job_search = UserJobSearchCRUD.get_by_user(db, user_id)
        if not job_search:
            job_search = models.UserJobSearch(user_id=user_id)
            db.add(job_search)
            db.commit()
            db.refresh(job_search)
        return job_search

    @staticmethod
    def update(db: Session, job_search: models.UserJobSearch, update_data: Dict[str, Any]) -> models.UserJobSearch:
        for key, value in update_data.items():
            setattr(job_search, key, value)
        db.commit()
        db.refresh(job_search)
        return job_search

    @staticmethod
    def save_job_search_results(
        db: Session,
        user_id: str,
        profile: Dict[str, Any],
        jobs: List[Dict[str, Any]],
        search_summary: str = "",
        recommended_search_terms: List[str] = None
    ) -> models.UserJobSearch:
        """Save or update job search results for a user"""
        job_search = UserJobSearchCRUD.get_or_create(db, user_id)
        
        # Update profile data
        job_search.job_title = profile.get('job_title')
        job_search.alternative_titles = profile.get('alternative_titles', [])
        job_search.skill_level = profile.get('skill_level')
        job_search.years_experience = profile.get('years_experience')
        job_search.industry = profile.get('industry')
        job_search.key_skills = profile.get('key_skills', [])
        job_search.search_keywords = profile.get('search_keywords', '')
        job_search.search_summary = search_summary
        job_search.recommended_search_terms = recommended_search_terms or []
        
        # Update job results
        job_search.latest_jobs = jobs
        job_search.total_jobs_found = len(jobs)
        
        db.commit()
        db.refresh(job_search)
        return job_search

    @staticmethod
    def reset_weekly_goal(db: Session, user_id: str) -> models.WeeklyGoal:
        """Reset goal for new week"""
        goal = WeeklyGoalCRUD.get_or_create(db, user_id)
        
        today = datetime.utcnow().date()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        goal.current = 0
        goal.week_start = datetime.combine(week_start, datetime.min.time())
        goal.week_end = datetime.combine(week_end, datetime.max.time())
        
        db.commit()
        db.refresh(goal)
        return goal


# LearningItem CRUD
class LearningItemCRUD:
    """CRUD operations for learning items (certifications, resources, projects)"""
    
    @staticmethod
    def get_by_id(db: Session, item_id: str) -> Optional[models.LearningItem]:
        return db.query(models.LearningItem).filter(
            models.LearningItem.id == item_id
        ).first()
    
    @staticmethod
    def get_by_url(db: Session, url: str) -> Optional[models.LearningItem]:
        return db.query(models.LearningItem).filter(
            models.LearningItem.url == url
        ).first()
    
    @staticmethod
    def get_learning_items(
        db: Session,
        item_type: Optional[str] = None,
        provider: Optional[str] = None,
        level: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[models.LearningItem]:
        """Get learning items with optional filters"""
        query = db.query(models.LearningItem)
        
        if item_type:
            query = query.filter(models.LearningItem.item_type == item_type)
        if provider:
            query = query.filter(models.LearningItem.provider == provider)
        if level:
            query = query.filter(models.LearningItem.level == level)
        
        # Filter by tags (JSON contains)
        if tags:
            for tag in tags:
                query = query.filter(models.LearningItem.tags.contains([tag]))
        
        return query.order_by(models.LearningItem.created_at.desc()).offset(offset).limit(limit).all()
    
    @staticmethod
    def upsert_learning_item(
        db: Session,
        item_data: Dict[str, Any]
    ) -> models.LearningItem:
        """Insert or update a learning item based on URL uniqueness"""
        url = item_data.get('url')
        if not url:
            raise ValueError("URL is required for learning items")
        
        # Check if item exists
        existing = LearningItemCRUD.get_by_url(db, url)
        
        if existing:
            # Update existing item
            for key, value in item_data.items():
                if key != 'id' and value is not None:  # Don't overwrite id
                    setattr(existing, key, value)
            existing.last_verified_at = datetime.utcnow()
            db.commit()
            db.refresh(existing)
            return existing
        else:
            # Create new item
            item = models.LearningItem(**item_data)
            db.add(item)
            db.commit()
            db.refresh(item)
            return item
    
    @staticmethod
    def bulk_upsert(
        db: Session,
        items_data: List[Dict[str, Any]]
    ) -> Tuple[int, int]:
        """Bulk upsert learning items. Returns (created_count, updated_count)"""
        created = 0
        updated = 0
        
        for item_data in items_data:
            try:
                existing = LearningItemCRUD.get_by_url(db, item_data.get('url'))
                if existing:
                    LearningItemCRUD.upsert_learning_item(db, item_data)
                    updated += 1
                else:
                    LearningItemCRUD.upsert_learning_item(db, item_data)
                    created += 1
            except Exception as e:
                # Log error but continue processing
                print(f"Error upserting item {item_data.get('title', 'unknown')}: {e}")
                continue
        
        return created, updated
    
    @staticmethod
    def delete_stale_items(
        db: Session,
        older_than_days: int = 30,
        source_domain: Optional[str] = None
    ) -> int:
        """Delete items not verified within the specified timeframe"""
        cutoff_date = datetime.utcnow() - timedelta(days=older_than_days)
        
        query = db.query(models.LearningItem).filter(
            models.LearningItem.last_verified_at < cutoff_date
        )
        
        if source_domain:
            query = query.filter(models.LearningItem.source_domain == source_domain)
        
        deleted_count = query.delete(synchronize_session=False)
        db.commit()
        return deleted_count
    
    @staticmethod
    def get_items_by_skill_overlap(
        db: Session,
        skills: List[str],
        item_type: Optional[str] = None,
        limit: int = 50
    ) -> List[models.LearningItem]:
        """Get items that have tag overlap with provided skills"""
        query = db.query(models.LearningItem)
        
        if item_type:
            query = query.filter(models.LearningItem.item_type == item_type)
        
        # Filter items that have at least one matching tag
        if skills:
            conditions = []
            for skill in skills:
                conditions.append(models.LearningItem.tags.contains([skill.lower()]))
            if conditions:
                from sqlalchemy import or_
                query = query.filter(or_(*conditions))
        
        return query.limit(limit).all()
    
    @staticmethod
    def count_by_type(db: Session) -> Dict[str, int]:
        """Get count of items by type"""
        from sqlalchemy import func
        
        results = db.query(
            models.LearningItem.item_type,
            func.count(models.LearningItem.id)
        ).group_by(models.LearningItem.item_type).all()
        
        return {item_type.value: count for item_type, count in results}