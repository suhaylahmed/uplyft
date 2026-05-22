"""Tests for evaluation_service.py"""

import pytest
from unittest.mock import AsyncMock, patch
from app.services.evaluation_service import EvaluationService


SAMPLE_JD = """Senior Platform Engineer at Anthropic
Build and maintain Kubernetes clusters for LLM serving infrastructure.
Requirements:
- 5+ years Python/Go experience
- Kubernetes, Docker, Terraform
- CI/CD pipeline design
- Experience with GPU clusters is a plus
Salary: $180k-$250k. Remote-friendly."""

SAMPLE_RESUME = """John Doe - Software Engineer
Experience:
- Platform Engineer at Google (2019-2024): Managed Kubernetes clusters serving 10M requests/day.
  Built CI/CD pipelines reducing deploy time by 70%.
- Backend Developer at Startup (2017-2019): Python/Django REST APIs.
Skills: Python, Go, Kubernetes, Docker, Terraform, AWS, CI/CD, PostgreSQL
Education: BS Computer Science, MIT"""


class TestEvaluationService:
    def setup_method(self):
        self.service = EvaluationService()

    @pytest.mark.asyncio
    @patch("app.services.evaluation_service.OpenAIClient")
    async def test_evaluate_block_a_returns_archetype(self, mock_openai_cls):
        mock_client = AsyncMock()
        mock_client.generate = AsyncMock(return_value={
            "archetype": "PLATFORM_INFRA",
            "domain": "AI Infrastructure",
            "function": "Platform Engineering",
            "seniority": "Senior",
            "remote_policy": "Remote-friendly",
            "team_size": "Unknown",
            "one_liner": "Senior platform role managing K8s for LLM infra"
        })
        mock_openai_cls.return_value = mock_client
        self.service.openai = mock_client

        result = await self.service.evaluate_block_a(SAMPLE_JD)
        assert result is not None
        assert "archetype" in result
        assert result["archetype"] == "PLATFORM_INFRA"

    def test_compute_overall_score_strong_fit(self):
        blocks = {
            "block_b": {"overall_fit": "strong"},
            "block_c": {"mismatch": "aligned"},
            "block_g": {"tier": "HIGH_CONFIDENCE", "confidence_score": 0.9},
        }
        ats_score = 85
        score = self.service.compute_overall_score(blocks, ats_score)
        assert 1.0 <= score <= 5.0

    def test_compute_overall_score_weak_fit(self):
        blocks = {
            "block_b": {"overall_fit": "weak"},
            "block_c": {"mismatch": "underqualified"},
            "block_g": {"tier": "SUSPICIOUS", "confidence_score": 0.2},
        }
        ats_score = 30
        score = self.service.compute_overall_score(blocks, ats_score)
        assert score < 3.0

    def test_compute_overall_score_clamped(self):
        blocks = {
            "block_b": {"overall_fit": "strong"},
            "block_c": {"mismatch": "aligned"},
            "block_g": {"tier": "HIGH_CONFIDENCE", "confidence_score": 1.0},
        }
        score = self.service.compute_overall_score(blocks, 100)
        assert score <= 5.0
        assert score >= 1.0
