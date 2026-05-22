"""Service for analyzing patterns in a user's application history."""

import logging
from collections import defaultdict
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.db.models import ApplicationStatus, JobApplication, JobEvaluation

logger = logging.getLogger(__name__)

# Statuses that represent a terminal negative outcome
REJECTION_STATUSES = {
    ApplicationStatus.REJECTED,
    ApplicationStatus.WITHDRAWN,
    ApplicationStatus.DISCARDED,
}

# Statuses indicating the user actually applied (past discovery/eval)
APPLIED_STATUSES = {
    ApplicationStatus.APPLIED,
    ApplicationStatus.SCREENING,
    ApplicationStatus.RESPONDED,
    ApplicationStatus.INTERVIEW,
    ApplicationStatus.OFFER,
    ApplicationStatus.REJECTED,
    ApplicationStatus.WITHDRAWN,
}

INTERVIEW_STATUSES = {ApplicationStatus.INTERVIEW, ApplicationStatus.OFFER}


class PatternAnalyzer:
    """Analyze a user's application history to find actionable patterns."""

    def analyze(self, user_id: str, db: Session) -> Dict[str, Any]:
        """Full pattern analysis of user's application history."""
        applications = (
            db.query(JobApplication)
            .filter(JobApplication.user_id == user_id)
            .all()
        )
        evaluations = (
            db.query(JobEvaluation)
            .filter(JobEvaluation.user_id == user_id)
            .all()
        )

        archetype_stats = self._compute_archetype_stats(evaluations, applications)
        rejection_analysis = self._compute_rejection_analysis(applications)
        score_by_outcome = self._compute_score_by_outcome(evaluations, applications)
        insights = self._generate_insights(
            archetype_stats, rejection_analysis, score_by_outcome
        )

        return {
            "total_applications": len(applications),
            "total_evaluations": len(evaluations),
            "archetype_stats": archetype_stats,
            "rejection_analysis": rejection_analysis,
            "avg_score_by_outcome": score_by_outcome,
            "insights": insights,
        }

    # ── Private helpers ────────────────────────────────────────────────────

    def _compute_archetype_stats(
        self,
        evaluations: List[JobEvaluation],
        applications: List[JobApplication],
    ) -> List[Dict[str, Any]]:
        """Group evaluations by archetype, cross-reference with applications."""
        app_by_id = {app.id: app for app in applications}

        groups: Dict[str, Dict[str, int]] = defaultdict(
            lambda: {"total": 0, "applied": 0, "interviews": 0, "offers": 0}
        )

        for ev in evaluations:
            archetype = ev.archetype or "UNKNOWN"
            groups[archetype]["total"] += 1

            linked_app = app_by_id.get(ev.job_application_id) if ev.job_application_id else None
            if linked_app:
                if linked_app.status in APPLIED_STATUSES:
                    groups[archetype]["applied"] += 1
                if linked_app.status in INTERVIEW_STATUSES:
                    groups[archetype]["interviews"] += 1
                if linked_app.status == ApplicationStatus.OFFER:
                    groups[archetype]["offers"] += 1

        return [
            {
                "archetype": arch,
                "total": counts["total"],
                "applied": counts["applied"],
                "interviews": counts["interviews"],
                "offers": counts["offers"],
                "success_rate": round(
                    (counts["offers"] / counts["applied"] * 100)
                    if counts["applied"] > 0
                    else 0.0,
                    1,
                ),
            }
            for arch, counts in sorted(groups.items())
        ]

    def _compute_rejection_analysis(
        self, applications: List[JobApplication]
    ) -> List[Dict[str, Any]]:
        """Determine at which stage applications were rejected/ended negatively."""
        stage_counts: Dict[str, int] = defaultdict(int)

        for app in applications:
            if app.status in REJECTION_STATUSES:
                stage_counts[app.status.value] += 1

        total = sum(stage_counts.values())
        return [
            {
                "stage": stage,
                "count": count,
                "percentage": round((count / total * 100) if total > 0 else 0.0, 1),
            }
            for stage, count in sorted(stage_counts.items())
        ]

    def _compute_score_by_outcome(
        self,
        evaluations: List[JobEvaluation],
        applications: List[JobApplication],
    ) -> Dict[str, float]:
        """Average overall_score grouped by the linked application status."""
        app_by_id = {app.id: app for app in applications}
        buckets: Dict[str, List[float]] = defaultdict(list)

        for ev in evaluations:
            linked_app = app_by_id.get(ev.job_application_id) if ev.job_application_id else None
            status_key = linked_app.status.value if linked_app else "NO_APPLICATION"
            buckets[status_key].append(ev.overall_score)

        return {
            status: round(sum(scores) / len(scores), 2)
            for status, scores in sorted(buckets.items())
            if scores
        }

    def _generate_insights(
        self,
        archetype_stats: List[Dict[str, Any]],
        rejection_analysis: List[Dict[str, Any]],
        score_by_outcome: Dict[str, float],
    ) -> List[Dict[str, str]]:
        """Produce actionable insights from computed statistics."""
        insights: List[Dict[str, str]] = []

        # Archetype-based insights
        for stat in archetype_stats:
            if stat["applied"] > 0 and stat["success_rate"] > 50:
                insights.append(
                    {
                        "category": "archetype",
                        "insight": (
                            f"Your strongest archetype is {stat['archetype']} "
                            f"with a {stat['success_rate']}% success rate"
                        ),
                        "recommendation": (
                            f"Focus more applications on {stat['archetype']} roles"
                        ),
                        "confidence": "high" if stat["applied"] >= 5 else "medium",
                    }
                )

        # Rejection-stage insights
        for rej in rejection_analysis:
            if rej["stage"] == ApplicationStatus.REJECTED.value and rej["percentage"] > 50:
                screening_pct = next(
                    (
                        r["percentage"]
                        for r in rejection_analysis
                        if r["stage"] == ApplicationStatus.REJECTED.value
                    ),
                    0,
                )
                if screening_pct > 50:
                    insights.append(
                        {
                            "category": "general",
                            "insight": (
                                f"Most terminations ({rej['percentage']}%) are outright rejections"
                            ),
                            "recommendation": (
                                "Resume may need optimization for ATS — "
                                "consider tailoring keywords to each job description"
                            ),
                            "confidence": "high",
                        }
                    )

        # Score-to-outcome correlation
        offer_avg = score_by_outcome.get(ApplicationStatus.OFFER.value)
        rejected_avg = score_by_outcome.get(ApplicationStatus.REJECTED.value)

        if offer_avg is not None and rejected_avg is not None:
            if rejected_avg >= offer_avg and rejected_avg > 0:
                insights.append(
                    {
                        "category": "score",
                        "insight": (
                            "High-scoring evaluations are still getting rejected"
                        ),
                        "recommendation": (
                            "Consider improving interview prep — "
                            "your resume matches well but conversion is low"
                        ),
                        "confidence": "medium",
                    }
                )

        if offer_avg is not None and rejected_avg is not None:
            if offer_avg > 0 and rejected_avg > 0 and offer_avg < rejected_avg * 0.8:
                insights.append(
                    {
                        "category": "score",
                        "insight": (
                            "Low-scoring evaluations are succeeding more than expected"
                        ),
                        "recommendation": (
                            "Your network may be compensating — keep it up "
                            "and continue leveraging personal connections"
                        ),
                        "confidence": "medium",
                    }
                )

        # Fallback when there's not enough data
        if not insights:
            insights.append(
                {
                    "category": "general",
                    "insight": "Not enough data to generate strong patterns yet",
                    "recommendation": (
                        "Keep tracking applications and evaluations to unlock insights"
                    ),
                    "confidence": "low",
                }
            )

        return insights
