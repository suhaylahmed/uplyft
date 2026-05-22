"""Tests for the PatternAnalyzer service."""

import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.db.models import ApplicationStatus
from app.services.pattern_analyzer import PatternAnalyzer


# ── Helpers ────────────────────────────────────────────────────────────────────


def _make_app(status, app_id=None):
    """Create a mock JobApplication."""
    return SimpleNamespace(
        id=app_id or str(uuid.uuid4()),
        user_id="user-1",
        company="Acme",
        position="Engineer",
        status=status,
    )


def _make_eval(archetype, overall_score, job_application_id=None):
    """Create a mock JobEvaluation."""
    return SimpleNamespace(
        id=str(uuid.uuid4()),
        user_id="user-1",
        archetype=archetype,
        overall_score=overall_score,
        job_application_id=job_application_id,
    )


# ── Fixtures ───────────────────────────────────────────────────────────────────


@pytest.fixture
def analyzer():
    return PatternAnalyzer()


# ── Tests ──────────────────────────────────────────────────────────────────────


class TestArchetypeStats:
    """Test archetype statistics calculation with mixed outcomes."""

    def test_single_archetype_all_offers(self, analyzer):
        app1 = _make_app(ApplicationStatus.OFFER)
        app2 = _make_app(ApplicationStatus.OFFER)
        evals = [
            _make_eval("PLATFORM_INFRA", 85.0, app1.id),
            _make_eval("PLATFORM_INFRA", 90.0, app2.id),
        ]

        stats = analyzer._compute_archetype_stats(evals, [app1, app2])

        assert len(stats) == 1
        assert stats[0]["archetype"] == "PLATFORM_INFRA"
        assert stats[0]["total"] == 2
        assert stats[0]["applied"] == 2
        assert stats[0]["offers"] == 2
        assert stats[0]["success_rate"] == 100.0

    def test_multiple_archetypes_mixed_outcomes(self, analyzer):
        app_offer = _make_app(ApplicationStatus.OFFER)
        app_rejected = _make_app(ApplicationStatus.REJECTED)
        app_interview = _make_app(ApplicationStatus.INTERVIEW)

        evals = [
            _make_eval("AGENTIC_ML", 80.0, app_offer.id),
            _make_eval("AGENTIC_ML", 70.0, app_rejected.id),
            _make_eval("PLATFORM_INFRA", 60.0, app_interview.id),
        ]

        stats = analyzer._compute_archetype_stats(
            evals, [app_offer, app_rejected, app_interview]
        )

        ml_stat = next(s for s in stats if s["archetype"] == "AGENTIC_ML")
        assert ml_stat["total"] == 2
        assert ml_stat["applied"] == 2
        assert ml_stat["offers"] == 1
        assert ml_stat["success_rate"] == 50.0

        infra_stat = next(s for s in stats if s["archetype"] == "PLATFORM_INFRA")
        assert infra_stat["interviews"] == 1
        assert infra_stat["offers"] == 0

    def test_evaluation_without_linked_app(self, analyzer):
        evals = [_make_eval("SOLUTIONS_ARCHITECT", 75.0, None)]

        stats = analyzer._compute_archetype_stats(evals, [])

        assert len(stats) == 1
        assert stats[0]["total"] == 1
        assert stats[0]["applied"] == 0
        assert stats[0]["success_rate"] == 0.0

    def test_unknown_archetype(self, analyzer):
        app = _make_app(ApplicationStatus.APPLIED)
        evals = [_make_eval(None, 50.0, app.id)]

        stats = analyzer._compute_archetype_stats(evals, [app])

        assert stats[0]["archetype"] == "UNKNOWN"


class TestRejectionAnalysis:
    """Test rejection analysis distribution."""

    def test_all_rejected(self, analyzer):
        apps = [_make_app(ApplicationStatus.REJECTED) for _ in range(4)]

        result = analyzer._compute_rejection_analysis(apps)

        assert len(result) == 1
        assert result[0]["stage"] == "REJECTED"
        assert result[0]["count"] == 4
        assert result[0]["percentage"] == 100.0

    def test_mixed_terminal_statuses(self, analyzer):
        apps = [
            _make_app(ApplicationStatus.REJECTED),
            _make_app(ApplicationStatus.REJECTED),
            _make_app(ApplicationStatus.WITHDRAWN),
            _make_app(ApplicationStatus.DISCARDED),
        ]

        result = analyzer._compute_rejection_analysis(apps)

        stages = {r["stage"]: r for r in result}
        assert stages["REJECTED"]["count"] == 2
        assert stages["REJECTED"]["percentage"] == 50.0
        assert stages["WITHDRAWN"]["count"] == 1
        assert stages["DISCARDED"]["count"] == 1

    def test_non_terminal_statuses_excluded(self, analyzer):
        apps = [
            _make_app(ApplicationStatus.APPLIED),
            _make_app(ApplicationStatus.INTERVIEW),
            _make_app(ApplicationStatus.OFFER),
        ]

        result = analyzer._compute_rejection_analysis(apps)

        assert result == []


class TestScoreByOutcome:
    """Test score-to-outcome correlation."""

    def test_average_scores_grouped(self, analyzer):
        app_offer = _make_app(ApplicationStatus.OFFER)
        app_rej = _make_app(ApplicationStatus.REJECTED)

        evals = [
            _make_eval("X", 90.0, app_offer.id),
            _make_eval("X", 80.0, app_offer.id),
            _make_eval("X", 50.0, app_rej.id),
        ]

        result = analyzer._compute_score_by_outcome(evals, [app_offer, app_rej])

        assert result["OFFER"] == 85.0
        assert result["REJECTED"] == 50.0

    def test_no_linked_application(self, analyzer):
        evals = [_make_eval("X", 70.0, None)]

        result = analyzer._compute_score_by_outcome(evals, [])

        assert "NO_APPLICATION" in result
        assert result["NO_APPLICATION"] == 70.0


class TestInsightGeneration:
    """Test that insights are generated with required fields."""

    def test_high_success_archetype_insight(self, analyzer):
        archetype_stats = [
            {
                "archetype": "PLATFORM_INFRA",
                "total": 10,
                "applied": 6,
                "interviews": 4,
                "offers": 4,
                "success_rate": 66.7,
            }
        ]

        insights = analyzer._generate_insights(archetype_stats, [], {})

        assert len(insights) >= 1
        assert any("strongest archetype" in i["insight"] for i in insights)
        # Verify required fields
        for insight in insights:
            assert "category" in insight
            assert "insight" in insight
            assert "recommendation" in insight
            assert "confidence" in insight

    def test_high_rejection_insight(self, analyzer):
        rejection_analysis = [
            {"stage": "REJECTED", "count": 8, "percentage": 80.0},
        ]

        insights = analyzer._generate_insights([], rejection_analysis, {})

        assert any("ATS" in i["recommendation"] for i in insights)

    def test_score_correlation_high_score_rejected(self, analyzer):
        score_by_outcome = {"OFFER": 60.0, "REJECTED": 80.0}

        insights = analyzer._generate_insights([], [], score_by_outcome)

        assert any("interview prep" in i["recommendation"].lower() for i in insights)

    def test_low_score_succeeding(self, analyzer):
        score_by_outcome = {"OFFER": 40.0, "REJECTED": 80.0}

        insights = analyzer._generate_insights([], [], score_by_outcome)

        assert any("network" in i["recommendation"].lower() for i in insights)

    def test_fallback_when_no_patterns(self, analyzer):
        insights = analyzer._generate_insights([], [], {})

        assert len(insights) == 1
        assert insights[0]["confidence"] == "low"
        assert "Not enough data" in insights[0]["insight"]


class TestFullAnalysis:
    """Test the full analyze() method including empty-data handling."""

    def test_empty_data_returns_valid_structure(self, analyzer):
        db = MagicMock()
        db.query.return_value.filter.return_value.all.return_value = []

        result = analyzer.analyze("user-1", db)

        assert result["total_applications"] == 0
        assert result["total_evaluations"] == 0
        assert result["archetype_stats"] == []
        assert result["rejection_analysis"] == []
        assert result["avg_score_by_outcome"] == {}
        assert len(result["insights"]) >= 1  # fallback insight

    def test_full_analysis_with_data(self, analyzer):
        app1 = _make_app(ApplicationStatus.OFFER)
        app2 = _make_app(ApplicationStatus.REJECTED)
        eval1 = _make_eval("PLATFORM_INFRA", 90.0, app1.id)
        eval2 = _make_eval("PLATFORM_INFRA", 50.0, app2.id)

        db = MagicMock()
        db.query.return_value.filter.return_value.all.side_effect = [
            [app1, app2],
            [eval1, eval2],
        ]

        result = analyzer.analyze("user-1", db)

        assert result["total_applications"] == 2
        assert result["total_evaluations"] == 2
        assert len(result["archetype_stats"]) == 1
        assert result["archetype_stats"][0]["archetype"] == "PLATFORM_INFRA"
