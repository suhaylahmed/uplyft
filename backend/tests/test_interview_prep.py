"""Tests for interview preparation service and routes."""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.interview_prep import StoryCreate, StoryUpdate
from app.services.interview_prep_service import InterviewPrepService


# ── Helpers ────────────────────────────────────────────────────────────


def _make_story(**overrides):
    """Create a mock UserStory object."""
    defaults = dict(
        id=str(uuid.uuid4()),
        user_id="user-1",
        source_evaluation_id=None,
        situation="Led migration project",
        task="Reduce downtime during cutover",
        action="Implemented blue-green deployment",
        result="Zero-downtime migration achieved",
        reflection="Planning is key",
        tags=["leadership", "devops"],
        is_favorite=False,
        created_at=datetime.now(timezone.utc),
        updated_at=None,
    )
    defaults.update(overrides)
    story = MagicMock()
    for k, v in defaults.items():
        setattr(story, k, v)
    return story


def _make_intel(**overrides):
    """Create a mock CompanyIntel object."""
    defaults = dict(
        id=str(uuid.uuid4()),
        company_name="acme",
        process_overview={"stages": ["phone", "onsite"]},
        common_questions={"behavioral": ["Tell me about a time..."]},
        culture_signals={"values": ["innovation"]},
        known_quirks="Pair programming round",
        sources={"glassdoor": True},
        last_updated=datetime.now(timezone.utc),
    )
    defaults.update(overrides)
    intel = MagicMock()
    for k, v in defaults.items():
        setattr(intel, k, v)
    return intel


# ── Story CRUD Tests ──────────────────────────────────────────────────


class TestStoryCRUD:
    def setup_method(self):
        self.service = InterviewPrepService()
        self.db = MagicMock()
        self.user_id = "user-1"

    def test_create_story(self):
        data = StoryCreate(
            situation="Situation A",
            task="Task A",
            action="Action A",
            result="Result A",
            tags=["python"],
        )
        self.db.add = MagicMock()
        self.db.commit = MagicMock()
        self.db.refresh = MagicMock()

        story = self.service.create_story(self.user_id, data, self.db)

        self.db.add.assert_called_once()
        self.db.commit.assert_called_once()
        self.db.refresh.assert_called_once()
        added = self.db.add.call_args[0][0]
        assert added.situation == "Situation A"
        assert added.tags == ["python"]

    def test_get_stories_no_filter(self):
        mock_stories = [_make_story(), _make_story(tags=["backend"])]
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.order_by.return_value = query
        query.all.return_value = mock_stories

        result = self.service.get_stories(self.user_id, self.db)
        assert len(result) == 2

    def test_get_stories_with_tag_filter(self):
        story1 = _make_story(tags=["leadership", "devops"])
        story2 = _make_story(tags=["backend"])
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.order_by.return_value = query
        query.all.return_value = [story1, story2]

        result = self.service.get_stories(self.user_id, self.db, tags=["leadership"])
        assert len(result) == 1

    def test_update_story_found(self):
        existing = _make_story()
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = existing

        data = StoryUpdate(situation="Updated situation")
        result = self.service.update_story(existing.id, self.user_id, data, self.db)

        assert result is not None
        assert existing.situation == "Updated situation"
        self.db.commit.assert_called_once()

    def test_update_story_not_found(self):
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = None

        data = StoryUpdate(situation="Updated")
        result = self.service.update_story("missing-id", self.user_id, data, self.db)
        assert result is None

    def test_delete_story_found(self):
        existing = _make_story()
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = existing

        assert self.service.delete_story(existing.id, self.user_id, self.db) is True
        self.db.delete.assert_called_once_with(existing)
        self.db.commit.assert_called_once()

    def test_delete_story_not_found(self):
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = None

        assert self.service.delete_story("nope", self.user_id, self.db) is False

    def test_toggle_favorite(self):
        existing = _make_story(is_favorite=False)
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = existing

        result = self.service.toggle_favorite(existing.id, self.user_id, self.db)
        assert result.is_favorite is True
        self.db.commit.assert_called_once()


# ── Company Intel Caching Tests ───────────────────────────────────────


class TestCompanyIntel:
    def setup_method(self):
        self.service = InterviewPrepService()
        self.db = MagicMock()

    @pytest.mark.asyncio
    async def test_returns_cached_intel(self):
        """Fresh cached intel should be returned without LLM call."""
        cached = _make_intel(last_updated=datetime.now(timezone.utc))
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = cached

        with patch.object(self.service.openai, "generate_with_web_search") as mock_llm:
            result = await self.service.get_or_refresh_company_intel("Acme", self.db)
            mock_llm.assert_not_called()
            assert result.company_name == "acme"

    @pytest.mark.asyncio
    async def test_refreshes_stale_intel(self):
        """Intel older than 30 days should be refreshed."""
        stale = _make_intel(last_updated=datetime.now(timezone.utc) - timedelta(days=31))
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = stale

        llm_response = {
            "process_overview": {"stages": ["phone", "panel"]},
            "common_questions": {"system_design": ["Design a cache"]},
            "culture_signals": {"values": ["speed"]},
            "known_quirks": "Take-home assignment",
            "sources": {"levels.fyi": True},
        }

        with patch.object(
            self.service.openai, "generate_with_web_search", new_callable=AsyncMock, return_value=llm_response
        ):
            result = await self.service.get_or_refresh_company_intel("Acme", self.db)
            assert result.process_overview == {"stages": ["phone", "panel"]}
            self.db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_force_refresh(self):
        """force_refresh=True should call LLM even if cache is fresh."""
        cached = _make_intel(last_updated=datetime.now(timezone.utc))
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = cached

        llm_response = {
            "process_overview": {"stages": ["updated"]},
            "common_questions": {},
            "culture_signals": {},
            "known_quirks": "",
            "sources": {},
        }

        with patch.object(
            self.service.openai, "generate_with_web_search", new_callable=AsyncMock, return_value=llm_response
        ):
            result = await self.service.get_or_refresh_company_intel("Acme", self.db, force_refresh=True)
            assert result.process_overview == {"stages": ["updated"]}

    @pytest.mark.asyncio
    async def test_creates_new_intel(self):
        """No cached intel should create new record."""
        query = MagicMock()
        self.db.query.return_value = query
        query.filter.return_value = query
        query.first.return_value = None

        llm_response = {
            "process_overview": {"stages": ["phone"]},
            "common_questions": {},
            "culture_signals": {},
            "known_quirks": "None known",
            "sources": {},
        }

        with patch.object(
            self.service.openai, "generate_with_web_search", new_callable=AsyncMock, return_value=llm_response
        ):
            await self.service.get_or_refresh_company_intel("NewCo", self.db)
            self.db.add.assert_called_once()
            self.db.commit.assert_called()


# ── Story Matching Tests ──────────────────────────────────────────────


class TestStoryMatching:
    def setup_method(self):
        self.service = InterviewPrepService()
        self.db = MagicMock()
        self.user_id = "user-1"

    @pytest.mark.asyncio
    async def test_match_stories_to_role(self):
        story1 = _make_story(id="s1", tags=["leadership"])
        story2 = _make_story(id="s2", tags=["backend"])
        intel = _make_intel()

        # Mock get_stories
        with patch.object(self.service, "get_stories", return_value=[story1, story2]):
            # Mock get_or_refresh_company_intel
            with patch.object(
                self.service, "get_or_refresh_company_intel", new_callable=AsyncMock, return_value=intel
            ):
                llm_response = {
                    "matched_story_ids": ["s1"],
                    "suggested_questions": [
                        "Tell me about a leadership challenge",
                        "How do you handle conflict?",
                    ],
                }
                with patch.object(
                    self.service.openai, "generate", new_callable=AsyncMock, return_value=llm_response
                ):
                    result = await self.service.match_stories_to_role(
                        self.user_id, "Acme", "SWE", None, self.db
                    )

                    assert len(result["matched_stories"]) == 1
                    assert result["matched_stories"][0].id == "s1"
                    assert len(result["suggested_questions"]) == 2
                    assert result["company_intel"] is intel
