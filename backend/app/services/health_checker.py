"""Data integrity validation service."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import models


class HealthChecker:
    def __init__(self, db: Session):
        self.db = db

    def check_all(self, user_id: str) -> dict:
        """Run all health checks for a user. Returns dict of check_name -> {status, details}."""
        return {
            "canonical_statuses": self.check_canonical_statuses(user_id),
            "orphaned_evaluations": self.check_orphaned_evaluations(user_id),
            "duplicate_applications": self.check_duplicate_applications(user_id),
            "story_references": self.check_story_references(user_id),
            "pipeline_integrity": self.check_pipeline_integrity(user_id),
        }

    def check_canonical_statuses(self, user_id: str) -> dict:
        """Verify all application statuses are valid enum values."""
        valid = {s.value for s in models.ApplicationStatus}
        apps = (
            self.db.query(models.JobApplication)
            .filter(models.JobApplication.user_id == user_id)
            .all()
        )
        invalid = [a.id for a in apps if a.status not in valid]
        return {"status": "pass" if not invalid else "fail", "invalid_ids": invalid}

    def check_orphaned_evaluations(self, user_id: str) -> dict:
        """Find evaluations not linked to any application."""
        evals = (
            self.db.query(models.JobEvaluation)
            .filter(
                models.JobEvaluation.user_id == user_id,
                models.JobEvaluation.job_application_id == None,  # noqa: E711
            )
            .count()
        )
        return {"status": "info", "orphaned_count": evals}

    def check_duplicate_applications(self, user_id: str) -> dict:
        """Find duplicate applications (same company + role)."""
        dupes = (
            self.db.query(
                models.JobApplication.company,
                models.JobApplication.position,
                func.count().label("cnt"),
            )
            .filter(models.JobApplication.user_id == user_id)
            .group_by(models.JobApplication.company, models.JobApplication.position)
            .having(func.count() > 1)
            .all()
        )
        return {
            "status": "warn" if dupes else "pass",
            "duplicates": [
                {"company": d[0], "position": d[1], "count": d[2]} for d in dupes
            ],
        }

    def check_story_references(self, user_id: str) -> dict:
        """Verify story bank references valid evaluations."""
        stories = (
            self.db.query(models.UserStory)
            .filter(
                models.UserStory.user_id == user_id,
                models.UserStory.source_evaluation_id != None,  # noqa: E711
            )
            .all()
        )
        broken = []
        for s in stories:
            ev = (
                self.db.query(models.JobEvaluation)
                .filter(models.JobEvaluation.id == s.source_evaluation_id)
                .first()
            )
            if not ev:
                broken.append(s.id)
        return {"status": "fail" if broken else "pass", "broken_refs": broken}

    def check_pipeline_integrity(self, user_id: str) -> dict:
        """Verify pipeline items have URL or JD text."""
        items = (
            self.db.query(models.PipelineItem)
            .filter(
                models.PipelineItem.user_id == user_id,
                models.PipelineItem.url == None,  # noqa: E711
                models.PipelineItem.jd_text == None,  # noqa: E711
            )
            .count()
        )
        return {"status": "warn" if items else "pass", "empty_items": items}
