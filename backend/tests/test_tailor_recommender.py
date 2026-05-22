"""
Tests for TailorRecommender ranking logic.

These tests verify the deterministic ranking algorithm without network calls.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

from app.services.tailor_recommender import (
    TailorRecommender,
    RankedItem,
    SOURCE_TRUST_WEIGHTS,
)
from app.db.models import LearningItem, LearningItemType


class TestTailorRecommender:
    """Test suite for TailorRecommender"""
    
    @pytest.fixture
    def mock_db(self):
        """Create a mock database session"""
        return MagicMock()
    
    @pytest.fixture
    def recommender(self, mock_db):
        """Create a recommender instance with mock DB"""
        return TailorRecommender(mock_db)
    
    @pytest.fixture
    def sample_certification(self):
        """Create a sample certification item"""
        item = MagicMock(spec=LearningItem)
        item.id = "cert-1"
        item.item_type = LearningItemType.CERTIFICATION
        item.title = "AWS Solutions Architect Associate"
        item.provider = "AWS"
        item.url = "https://aws.amazon.com/cert1"
        item.summary = "Associate level certification"
        item.tags = ["aws", "cloud", "architecture"]
        item.level = "intermediate"
        item.cost = "$150"
        item.duration = "130 minutes"
        item.popularity_signals = {}
        item.source_domain = "aws.amazon.com"
        item.last_verified_at = datetime.utcnow()
        return item
    
    @pytest.fixture
    def sample_resource(self):
        """Create a sample resource item"""
        item = MagicMock(spec=LearningItem)
        item.id = "res-1"
        item.item_type = LearningItemType.RESOURCE
        item.title = "React Documentation"
        item.provider = "Meta"
        item.url = "https://react.dev"
        item.summary = "Official React docs"
        item.tags = ["react", "javascript", "frontend"]
        item.level = "beginner"
        item.cost = "free"
        item.duration = None
        item.popularity_signals = {}
        item.source_domain = "react.dev"
        item.last_verified_at = datetime.utcnow()
        return item
    
    @pytest.fixture
    def sample_project(self):
        """Create a sample project item"""
        item = MagicMock(spec=LearningItem)
        item.id = "proj-1"
        item.item_type = LearningItemType.PROJECT
        item.title = "React Todo App"
        item.provider = "GitHub"
        item.url = "https://github.com/example/todo"
        item.summary = "Sample todo app"
        item.tags = ["react", "javascript", "beginner"]
        item.level = "beginner"
        item.cost = "free"
        item.duration = "1 week"
        item.popularity_signals = {"stars": 5000, "forks": 1000}
        item.source_domain = "github.com"
        item.last_verified_at = datetime.utcnow()
        return item
    
    def test_normalize_level(self, recommender):
        """Test level normalization"""
        assert recommender._normalize_level("beginner") == "beginner"
        assert recommender._normalize_level("BEGINNER") == "beginner"
        assert recommender._normalize_level("entry") == "beginner"
        assert recommender._normalize_level("junior") == "beginner"
        assert recommender._normalize_level("intermediate") == "intermediate"
        assert recommender._normalize_level("mid") == "intermediate"
        assert recommender._normalize_level("advanced") == "advanced"
        assert recommender._normalize_level("senior") == "advanced"
        assert recommender._normalize_level("unknown") == "intermediate"  # Default
    
    def test_skill_overlap_score(self, recommender, sample_certification):
        """Test skill overlap scoring"""
        # Perfect overlap
        score = recommender._calculate_score(
            sample_certification,
            ["aws", "cloud", "architecture"],
            "intermediate"
        )
        assert score > 0.5  # Should have decent score
        
        # Partial overlap
        score_partial = recommender._calculate_score(
            sample_certification,
            ["aws", "python"],
            "intermediate"
        )
        assert score_partial < score  # Lower score with less overlap
        
        # No overlap
        score_none = recommender._calculate_score(
            sample_certification,
            ["python", "django"],
            "intermediate"
        )
        assert score_none < score_partial
    
    def test_source_trust_score(self, recommender):
        """Test source trust weighting"""
        # Create items with different sources
        trusted_item = MagicMock(spec=LearningItem)
        trusted_item.id = "trusted"
        trusted_item.item_type = LearningItemType.RESOURCE
        trusted_item.tags = ["python"]
        trusted_item.level = "intermediate"
        trusted_item.popularity_signals = {}
        trusted_item.source_domain = "aws.amazon.com"  # High trust
        trusted_item.last_verified_at = datetime.utcnow()
        
        unknown_item = MagicMock(spec=LearningItem)
        unknown_item.id = "unknown"
        unknown_item.item_type = LearningItemType.RESOURCE
        unknown_item.tags = ["python"]
        unknown_item.level = "intermediate"
        unknown_item.popularity_signals = {}
        unknown_item.source_domain = "unknown-blog.com"  # Low trust
        unknown_item.last_verified_at = datetime.utcnow()
        
        trusted_score = recommender._calculate_score(
            trusted_item, ["python"], "intermediate"
        )
        unknown_score = recommender._calculate_score(
            unknown_item, ["python"], "intermediate"
        )
        
        assert trusted_score > unknown_score
    
    def test_freshness_score(self, recommender, sample_certification):
        """Test freshness scoring"""
        # Recent item
        sample_certification.last_verified_at = datetime.utcnow()
        fresh_score = recommender._calculate_freshness_score(sample_certification)
        assert fresh_score == 1.0
        
        # Old item
        sample_certification.last_verified_at = datetime.utcnow() - timedelta(days=200)
        old_score = recommender._calculate_freshness_score(sample_certification)
        assert old_score == 0.4  # Score for items > 180 days
    
    def test_popularity_score_project(self, recommender, sample_project):
        """Test popularity score for projects"""
        # High popularity
        sample_project.popularity_signals = {"stars": 50000, "forks": 5000}
        high_score = recommender._calculate_popularity_score(sample_project)
        assert high_score > 0.8
        
        # Low popularity
        sample_project.popularity_signals = {"stars": 100, "forks": 10}
        low_score = recommender._calculate_popularity_score(sample_project)
        assert low_score < high_score
    
    def test_level_match_score(self, recommender):
        """Test level matching scores"""
        # Exact match
        assert recommender._calculate_level_match("intermediate", "intermediate") == 1.0
        
        # Adjacent levels
        assert recommender._calculate_level_match("beginner", "intermediate") == 0.7
        assert recommender._calculate_level_match("advanced", "intermediate") == 0.7
        
        # Different levels
        assert recommender._calculate_level_match("beginner", "advanced") < 0.7
        
        # No level specified
        assert recommender._calculate_level_match(None, "intermediate") == 0.5
    
    def test_rank_items(self, recommender, sample_certification, sample_resource):
        """Test ranking multiple items"""
        items = [sample_resource, sample_certification]
        
        # Skills match certification better
        ranked = recommender._rank_items(
            items,
            ["aws", "cloud", "architecture"],
            "intermediate"
        )
        
        assert len(ranked) == 2
        # Certification should rank higher due to skill overlap
        assert ranked[0].item.id == "cert-1"
    
    def test_ranked_item_to_dict(self, sample_certification):
        """Test converting RankedItem to dict"""
        ranked = RankedItem(
            item=sample_certification,
            score=0.95,
            why_relevant="Great match for cloud skills"
        )
        
        result = ranked.to_dict()
        
        assert result["id"] == "cert-1"
        assert result["title"] == "AWS Solutions Architect Associate"
        assert result["score"] == 0.95
        assert result["why_relevant"] == "Great match for cloud skills"
        assert "provider" in result
        assert "url" in result


class TestSourceTrustWeights:
    """Test source trust weight constants"""
    
    def test_trusted_sources_have_high_weights(self):
        """Verify trusted sources have weights >= 0.85"""
        trusted = ["aws.amazon.com", "docs.microsoft.com", "developer.mozilla.org"]
        for source in trusted:
            assert SOURCE_TRUST_WEIGHTS[source] >= 0.85
    
    def test_github_has_moderate_weight(self):
        """Verify GitHub has moderate trust weight"""
        assert SOURCE_TRUST_WEIGHTS["github.com"] == 0.9


class TestIntegrationWithoutOpenAI:
    """Integration tests without OpenAI calls"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database with sample data"""
        db = MagicMock()
        
        # Mock CRUD responses
        with patch("app.services.tailor_recommender.LearningItemCRUD") as mock_crud:
            mock_crud.get_items_by_skill_overlap.return_value = []
            mock_crud.get_learning_items.return_value = []
            yield db
    
    def test_get_recommendations_without_openai(self, mock_db):
        """Test getting recommendations without OpenAI"""
        recommender = TailorRecommender(mock_db, openai_client=None)
        
        with patch.object(recommender, "_get_candidates") as mock_get:
            mock_get.return_value = []
            
            results = recommender.get_recommendations(
                target_role="Software Engineer",
                skills=["python", "javascript"],
                experience_level="intermediate",
                use_openai=False,
            )
        
        assert "certifications" in results
        assert "resources" in results
        assert "projects" in results


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
