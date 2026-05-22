"""Tests for the HealthChecker data integrity service."""

from unittest.mock import MagicMock, patch, PropertyMock
import pytest

from app.services.health_checker import HealthChecker


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_app(id, status, user_id="u1", company="Acme", position="Eng"):
    app = MagicMock()
    app.id = id
    app.status = status
    app.user_id = user_id
    app.company = company
    app.position = position
    return app


def _mock_eval(id, user_id="u1", job_application_id=None):
    ev = MagicMock()
    ev.id = id
    ev.user_id = user_id
    ev.job_application_id = job_application_id
    return ev


def _mock_story(id, user_id="u1", source_evaluation_id=None):
    story = MagicMock()
    story.id = id
    story.user_id = user_id
    story.source_evaluation_id = source_evaluation_id
    return story


def _mock_pipeline(id, user_id="u1", url=None, jd_text=None):
    item = MagicMock()
    item.id = id
    item.user_id = user_id
    item.url = url
    item.jd_text = jd_text
    return item


_UNSET = object()


def _build_query_mock(return_all=_UNSET, return_count=_UNSET, return_first=_UNSET):
    """Build a chainable query mock (filter → group_by → having → all/count/first)."""
    q = MagicMock()
    q.filter.return_value = q
    q.group_by.return_value = q
    q.having.return_value = q
    if return_all is not _UNSET:
        q.all.return_value = return_all
    if return_count is not _UNSET:
        q.count.return_value = return_count
    if return_first is not _UNSET:
        q.first.return_value = return_first
    return q


# ---------------------------------------------------------------------------
# Tests: check_canonical_statuses
# ---------------------------------------------------------------------------

class TestCheckCanonicalStatuses:
    def test_all_valid(self):
        db = MagicMock()
        q = _build_query_mock(return_all=[
            _mock_app("a1", "APPLIED"),
            _mock_app("a2", "OFFER"),
        ])
        db.query.return_value = q

        result = HealthChecker(db).check_canonical_statuses("u1")
        assert result["status"] == "pass"
        assert result["invalid_ids"] == []

    def test_invalid_status(self):
        db = MagicMock()
        q = _build_query_mock(return_all=[
            _mock_app("a1", "APPLIED"),
            _mock_app("a2", "BOGUS_STATUS"),
        ])
        db.query.return_value = q

        result = HealthChecker(db).check_canonical_statuses("u1")
        assert result["status"] == "fail"
        assert "a2" in result["invalid_ids"]

    def test_empty_applications(self):
        db = MagicMock()
        q = _build_query_mock(return_all=[])
        db.query.return_value = q

        result = HealthChecker(db).check_canonical_statuses("u1")
        assert result["status"] == "pass"
        assert result["invalid_ids"] == []


# ---------------------------------------------------------------------------
# Tests: check_orphaned_evaluations
# ---------------------------------------------------------------------------

class TestCheckOrphanedEvaluations:
    def test_no_orphans(self):
        db = MagicMock()
        q = _build_query_mock(return_count=0)
        db.query.return_value = q

        result = HealthChecker(db).check_orphaned_evaluations("u1")
        assert result["status"] == "info"
        assert result["orphaned_count"] == 0

    def test_has_orphans(self):
        db = MagicMock()
        q = _build_query_mock(return_count=3)
        db.query.return_value = q

        result = HealthChecker(db).check_orphaned_evaluations("u1")
        assert result["status"] == "info"
        assert result["orphaned_count"] == 3


# ---------------------------------------------------------------------------
# Tests: check_duplicate_applications
# ---------------------------------------------------------------------------

class TestCheckDuplicateApplications:
    def test_no_duplicates(self):
        db = MagicMock()
        q = _build_query_mock(return_all=[])
        db.query.return_value = q

        result = HealthChecker(db).check_duplicate_applications("u1")
        assert result["status"] == "pass"
        assert result["duplicates"] == []

    def test_has_duplicates(self):
        db = MagicMock()
        q = _build_query_mock(return_all=[("Acme", "Eng", 2), ("Beta", "PM", 3)])
        db.query.return_value = q

        result = HealthChecker(db).check_duplicate_applications("u1")
        assert result["status"] == "warn"
        assert len(result["duplicates"]) == 2
        assert result["duplicates"][0] == {"company": "Acme", "position": "Eng", "count": 2}
        assert result["duplicates"][1] == {"company": "Beta", "position": "PM", "count": 3}


# ---------------------------------------------------------------------------
# Tests: check_story_references
# ---------------------------------------------------------------------------

class TestCheckStoryReferences:
    def test_all_refs_valid(self):
        db = MagicMock()

        story = _mock_story("s1", source_evaluation_id="e1")
        eval_obj = _mock_eval("e1")

        stories_q = _build_query_mock(return_all=[story])
        eval_q = _build_query_mock(return_first=eval_obj)

        def route_query(model):
            from app.db import models as m
            if model is m.UserStory:
                return stories_q
            return eval_q

        db.query.side_effect = route_query

        result = HealthChecker(db).check_story_references("u1")
        assert result["status"] == "pass"
        assert result["broken_refs"] == []

    def test_broken_reference(self):
        db = MagicMock()

        story = _mock_story("s1", source_evaluation_id="e_gone")

        stories_q = _build_query_mock(return_all=[story])
        eval_q = _build_query_mock(return_first=None)

        def route_query(model):
            from app.db import models as m
            if model is m.UserStory:
                return stories_q
            return eval_q

        db.query.side_effect = route_query

        result = HealthChecker(db).check_story_references("u1")
        assert result["status"] == "fail"
        assert "s1" in result["broken_refs"]


# ---------------------------------------------------------------------------
# Tests: check_pipeline_integrity
# ---------------------------------------------------------------------------

class TestCheckPipelineIntegrity:
    def test_all_have_content(self):
        db = MagicMock()
        q = _build_query_mock(return_count=0)
        db.query.return_value = q

        result = HealthChecker(db).check_pipeline_integrity("u1")
        assert result["status"] == "pass"
        assert result["empty_items"] == 0

    def test_empty_items(self):
        db = MagicMock()
        q = _build_query_mock(return_count=5)
        db.query.return_value = q

        result = HealthChecker(db).check_pipeline_integrity("u1")
        assert result["status"] == "warn"
        assert result["empty_items"] == 5


# ---------------------------------------------------------------------------
# Tests: check_all
# ---------------------------------------------------------------------------

class TestCheckAll:
    def test_returns_all_five_checks(self):
        db = MagicMock()

        # Route all queries to a generic passthrough mock
        q = MagicMock()
        q.filter.return_value = q
        q.group_by.return_value = q
        q.having.return_value = q
        q.all.return_value = []
        q.count.return_value = 0
        q.first.return_value = None
        db.query.return_value = q

        result = HealthChecker(db).check_all("u1")

        expected_keys = {
            "canonical_statuses",
            "orphaned_evaluations",
            "duplicate_applications",
            "story_references",
            "pipeline_integrity",
        }
        assert set(result.keys()) == expected_keys
        for key in expected_keys:
            assert "status" in result[key]
