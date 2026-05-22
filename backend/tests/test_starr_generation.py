"""Tests for STAR+R strategy generation."""

from unittest.mock import AsyncMock, patch

import pytest

from app.services.interview_prep_service import InterviewPrepService


class TestStarRGeneration:
    def setup_method(self):
        self.service = InterviewPrepService()

    @pytest.mark.asyncio
    async def test_generate_starr_templates_returns_strategies(self):
        """Should return one STAR+R strategy per question."""
        questions = [
            {"question": "Tell me about a leadership challenge", "category": "Behavioral"},
            {"question": "How do you optimize database queries?", "category": "Technical"},
        ]

        llm_response = {
            "strategies": [
                {
                    "question": "Tell me about a leadership challenge",
                    "category": "Behavioral",
                    "situation": "Led a team of 5 during a product launch",
                    "task": "Needed to coordinate across 3 departments",
                    "action": "Created daily standup meetings and a shared tracker",
                    "result": "Launched on time with zero blockers",
                    "reflection": "Regular communication prevents misalignment",
                },
                {
                    "question": "How do you optimize database queries?",
                    "category": "Technical",
                    "situation": "Production API had 3s response times",
                    "task": "Reduce query latency to under 200ms",
                    "action": "Added composite indexes and query plan analysis",
                    "result": "Response time dropped to 150ms, 95th percentile",
                    "reflection": "Always check EXPLAIN before optimizing blindly",
                },
            ]
        }

        with patch.object(
            self.service.openai, "generate", new_callable=AsyncMock, return_value=llm_response
        ):
            result = await self.service.generate_starr_templates(
                questions=questions,
                job_title="Software Engineer",
                company="Google",
                job_description_summary="Backend role focusing on distributed systems",
            )

            assert len(result["strategies"]) == 2
            assert result["strategies"][0]["situation"] == "Led a team of 5 during a product launch"
            assert result["strategies"][1]["category"] == "Technical"

    @pytest.mark.asyncio
    async def test_generate_starr_templates_empty_questions(self):
        """Empty questions list should return empty strategies."""
        result = await self.service.generate_starr_templates(
            questions=[],
            job_title="",
            company="",
            job_description_summary="",
        )
        assert result == {"strategies": []}

    @pytest.mark.asyncio
    async def test_generate_starr_templates_passes_context_in_prompt(self):
        """Should include job title, company, and JD summary in the LLM prompt."""
        questions = [{"question": "Why this company?", "category": "Behavioral"}]

        llm_response = {
            "strategies": [{
                "question": "Why this company?",
                "category": "Behavioral",
                "situation": "...",
                "task": "...",
                "action": "...",
                "result": "...",
                "reflection": "...",
            }]
        }

        with patch.object(
            self.service.openai, "generate", new_callable=AsyncMock, return_value=llm_response
        ) as mock_generate:
            await self.service.generate_starr_templates(
                questions=questions,
                job_title="Data Engineer",
                company="Meta",
                job_description_summary="ETL pipelines at scale",
            )

            prompt = mock_generate.call_args[1].get("prompt") or mock_generate.call_args[0][0]
            assert "Data Engineer" in prompt
            assert "Meta" in prompt
            assert "ETL pipelines at scale" in prompt
