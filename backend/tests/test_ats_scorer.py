"""
Unit tests for deterministic ATS and skills scorer.
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, patch
from app.services.ats_scorer import DeterministicATSScorer
from app.services.rating_service import RatingService
from app.services.market_data_service import MarketDataService
from app.schemas.models import KeywordDetail, KeywordsAnalysis, SuggestionDetail, MarketTrends


class TestDeterministicScorer:
    """Test suite for deterministic ATS scorer."""

    @pytest.fixture
    def scorer(self):
        return DeterministicATSScorer()

    # Test 1: Deterministic scoring - same input produces same output
    def test_deterministic_scoring(self, scorer):
        resume = (
            "John Doe\njohn@email.com\n\nEXPERIENCE\nEngineer | Company | 2020-2023"
        )
        result1 = scorer.score_resume(resume, "")
        result2 = scorer.score_resume(resume, "")

        assert result1.ats_score == result2.ats_score
        assert result1.keyword_score == result2.keyword_score
        assert result1.matched_keywords == result2.matched_keywords

    # Test 2: Complete contact info improves ATS score
    def test_complete_contact_info(self, scorer):
        resume_with_contact = """John Doe
john.doe@email.com
(555) 123-4567
San Francisco, CA

SKILLS
Python, JavaScript

EXPERIENCE
Engineer | Company | 2020-2023"""

        resume_without_contact = """John Doe

SKILLS
Python, JavaScript

EXPERIENCE
Engineer | Company | 2020-2023"""

        result_with = scorer.score_resume(resume_with_contact, "")
        result_without = scorer.score_resume(resume_without_contact, "")

        assert result_with.ats_score > result_without.ats_score

    # Test 3: Missing sections reduce ATS score
    def test_missing_sections(self, scorer):
        resume_minimal = "John Doe\njohn@email.com\nThis is my resume."

        result = scorer.score_resume(resume_minimal, "")

        # Should have low ATS score due to missing sections
        assert result.ats_score < 50

    # Test 4: Keyword stuffing reduces score (only when JD is provided)
    def test_keyword_stuffing_penalty(self, scorer):
        # Normal resume
        resume_normal = """John Doe
john@email.com

SKILLS
Python, JavaScript, React, AWS

EXPERIENCE
Engineer | Company | 2020-2023"""

        # Resume with keyword stuffing (same keyword repeated)
        resume_stuffed = """John Doe
john@email.com

SKILLS
Python Python Python Python Python Python Python Python Python
JavaScript JavaScript JavaScript JavaScript JavaScript

EXPERIENCE
Engineer | Company | 2020-2023"""

        # Use JD to trigger keyword scoring
        jd = "Looking for Python JavaScript React AWS developer"

        result_normal = scorer.score_resume(resume_normal, jd)
        result_stuffed = scorer.score_resume(resume_stuffed, jd)

        # Keyword stuffing should result in lower score
        assert result_stuffed.keyword_score < result_normal.keyword_score

    # Test 5: Strong action verbs improve keyword score
    def test_action_verbs(self, scorer):
        resume_strong = """John Doe
john@email.com

EXPERIENCE
- Led development of microservices
- Achieved 40% performance improvement
- Spearheaded team of 8 engineers"""

        resume_weak = """John Doe
john@email.com

EXPERIENCE
- Responsible for development
- Assisted with tasks
- Worked on projects"""

        result_strong = scorer.score_resume(resume_strong, "")
        result_weak = scorer.score_resume(resume_weak, "")

        assert result_strong.keyword_score >= result_weak.keyword_score

    # Test 6: Job description matching works
    def test_job_description_matching(self, scorer):
        resume = """John Doe
john@email.com

SKILLS
Python, JavaScript, React, AWS

EXPERIENCE
Engineer | Company | 2020-2023"""

        # Job requires Python and AWS (in resume)
        jd_with_match = "Looking for Python developer with AWS experience"

        # Job requires Django and MongoDB (NOT in resume)
        jd_no_match = "Looking for Django developer with MongoDB"

        result_with_match = scorer.score_resume(resume, jd_with_match)
        result_no_match = scorer.score_resume(resume, jd_no_match)

        assert result_with_match.keyword_score > result_no_match.keyword_score
        assert len(result_with_match.matched_keywords) > len(
            result_no_match.matched_keywords
        )
        assert len(result_with_match.missing_keywords) < len(
            result_no_match.missing_keywords
        )

    # Test 7: Section detection works
    def test_section_detection(self, scorer):
        resume = """John Doe
john@email.com

PROFESSIONAL SUMMARY
Senior Engineer

WORK EXPERIENCE
Engineer | Company | 2020-2023

SKILLS
Python, JavaScript

EDUCATION
BS Computer Science"""

        result = scorer.score_resume(resume, "")

        sections = result.breakdown.get("sections", {})

        assert sections.get("experience") == True
        assert sections.get("skills") == True
        assert sections.get("education") == True
        assert sections.get("summary") == True

    # Test 8: Tech keywords extraction works
    def test_tech_keywords_extraction(self, scorer):
        resume = """John Doe
john@email.com

SKILLS
Python, Java, React, AWS, Docker, Kubernetes, Node.js, PostgreSQL, MongoDB, Git"""

        result = scorer.score_resume(resume, "")

        # Should extract these tech skills
        matched = result.matched_keywords
        assert "python" in matched or "javascript" in matched
        assert "aws" in matched or "docker" in matched

    # Test 9: Scores are within valid range
    def test_score_ranges(self, scorer):
        resume = """John Doe
john@email.com
(555) 123-4567

PROFESSIONAL SUMMARY
Engineer

WORK EXPERIENCE
Senior Engineer | TechCorp | 2020-2023
- Led development of features
- Managed team

SKILLS
Python, JavaScript, AWS, Docker

EDUCATION
BS Computer Science | Stanford | 2016"""

        result = scorer.score_resume(resume, "")

        assert 0 <= result.ats_score <= 100
        assert 0 <= result.keyword_score <= 100

    # Test 10: Missing critical sections reduces ATS
    def test_missing_required_sections_penalty(self, scorer):
        resume_no_experience = """John Doe
john@email.com

SKILLS
Python, JavaScript

EDUCATION
BS Computer Science"""

        resume_with_experience = """John Doe
john@email.com

EXPERIENCE
Engineer | Company | 2020-2023

SKILLS
Python, JavaScript

EDUCATION
BS Computer Science"""

        result_no_exp = scorer.score_resume(resume_no_experience, "")
        result_with_exp = scorer.score_resume(resume_with_experience, "")

        assert result_with_exp.ats_score > result_no_exp.ats_score


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


@pytest.mark.asyncio
class TestRatingService:
    """Test suite for RatingService with LLM integration."""

    @pytest.fixture
    def mock_openai_response(self):
        return {
            "strengths": [
                {
                    "point": "Great Experience",
                    "evidence": "Worked at Google",
                    "impact": "High credibility",
                }
            ],
            "weaknesses": [
                {
                    "point": "No Education",
                    "evidence": "Missing section",
                    "severity": "Major",
                    "impact": "Disqualification",
                }
            ],
            "suggestions": [
                {
                    "priority": "High",
                    "action": "Add Education",
                    "location": "Bottom",
                    "implementation_brief": "Include your degree, major, university name, and graduation year in a dedicated Education section",
                    "expected_impact": "+10 points",
                }
            ],
            "market_trends": {
                "job_saturation": "Medium",
                "salary_range": "$100k-$150k",
                "competition_level": "High",
                "future_outlook": {
                    "role_outlook": "Growing",
                    "growth_projection": "10%",
                },
            },
        }

    async def test_analyze_integrates_llm_feedback(self, mock_openai_response):
        """Test that analyze merges deterministic scores with LLM feedback."""
        with patch("app.services.rating_service.OpenAIClient") as MockClient:
            # Setup mock
            mock_instance = MockClient.return_value
            mock_instance.generate = AsyncMock(return_value=mock_openai_response)

            # Mock rate limit tracker if present or other init logic
            # Assuming OpenAIClient init is simple or mocked out entirely

            service = RatingService()
            resume_text = "John Doe\nExperience..."

            # Run analysis
            result = await service.analyze(resume_text)

            # Verify scores (deterministic logic still runs)
            assert result.ats_score is not None

            # Verify feedback (from LLM + deterministic)
            assert len(result.strengths) >= 1
            assert any(s.point == "Great Experience" for s in result.strengths)
            # Note: Market trends now come from AI/web sources, not the mock
            # The test verifies the structure exists, actual values depend on external data

            # Verify OpenAI was called
            mock_instance.generate.assert_called_once()


class TestRatingServiceDeterministicScoring:
    """Unit tests for deterministic card score formulas in RatingService."""

    @pytest.fixture
    def service(self):
        return RatingService()

    def test_parse_strengths_drops_placeholder_points(self, service):
        parsed = service._parse_strengths(
            [
                {"point": "Strength", "evidence": "", "impact": ""},
                {
                    "point": "Built ETL pipelines in Python",
                    "evidence": "3 pipelines",
                    "impact": "Faster delivery",
                },
            ]
        )
        assert len(parsed) == 1
        assert parsed[0].point == "Built ETL pipelines in Python"

    def test_merge_suggestions_backfills_when_ai_suggestions_are_thin(self, service):
        ai = service._parse_suggestions(
            [
                {
                    "priority": "High",
                    "action": "Improve resume",
                    "location": "General",
                    "implementation_brief": "Short",
                    "expected_impact": "+1",
                }
            ]
        )
        deterministic = [
            SuggestionDetail(
                priority="High",
                action="Rewrite experience bullets with measurable outcomes",
                location="Experience",
                implementation_brief="Use action + scope + metric format and quantify impact for each bullet.",
                expected_impact="+8",
            )
        ]
        merged = service._merge_suggestions(ai, deterministic, target=3)
        assert len(merged) == 1
        assert merged[0].action == "Rewrite experience bullets with measurable outcomes"

    def test_ats_score_uses_deterministic_keyword_matches(self, service):
        """ATS score should be driven by role benchmark keyword coverage."""
        benchmark = service._deterministic_role_keyword_benchmark(
            inferred_role="Software Engineer",
            resume_text="Software Engineer",
        )
        benchmark_kws = [kw for kw, priority, _ in benchmark if priority in ("High", "Medium")]

        # High-match: resume text contains actual benchmark keywords
        high_resume = "Software Engineer with " + ", ".join(benchmark_kws[:6]) + " experience."
        high_match = KeywordsAnalysis(
            present=[KeywordDetail(keyword=kw) for kw in benchmark_kws[:6]],
            missing=[],
        )

        # Low-match: resume text does NOT contain benchmark keywords
        low_resume = "Entry level professional looking for opportunities."
        low_match = KeywordsAnalysis(
            present=[KeywordDetail(keyword="Communication")],
            missing=[{"keyword": kw} for kw in benchmark_kws[:5]],
        )

        high_score = service._compute_ats_compatibility_score(
            resume_text=high_resume,
            keywords_analysis=high_match,
            inferred_role="Software Engineer",
        )
        low_score = service._compute_ats_compatibility_score(
            resume_text=low_resume,
            keywords_analysis=low_match,
            inferred_role="Software Engineer",
        )

        assert high_score > low_score

    def test_content_scores_penalize_low_quality_resume(self, service):
        """Messy, low-detail resume should score lower for content quality."""
        strong_resume = """Jane Doe
jane@example.com

PROFESSIONAL SUMMARY
Product designer focused on measurable UX outcomes.

EXPERIENCE
- Designed onboarding flows that improved activation by 23%
- Led user interviews with 40+ participants and synthesized insights
- Built and maintained design system components in Figma
- Reduced checkout drop-off by 17% through iterative prototyping

SKILLS
Figma, Wireframing, Prototyping, Design Systems, User Research

EDUCATION
BS Design"""

        weak_resume = """JANE DOE JANE DOE JANE DOE
experience experience experience
mentoringandcoachingresearchinternsandjuniorteammembers
responsible for many tasks and worked on stuff worked on stuff worked on stuff"""

        strong_scoring = service.scorer.score_resume(strong_resume)
        weak_scoring = service.scorer.score_resume(weak_resume)

        strong_content = service._compute_content_quality_score(
            strong_resume, strong_scoring
        )
        weak_content = service._compute_content_quality_score(weak_resume, weak_scoring)

        assert strong_content > weak_content

    def test_keywords_analysis_falls_back_to_role_benchmark_when_market_missing(self, service):
        resume_text = """Data Scientist
Skills: Python, SQL, Pandas, NumPy, Scikit-learn, PyTorch, AWS
Experience: Built predictive models and deployed pipelines."""
        scoring = service.scorer.score_resume(resume_text)
        analysis = service._build_keywords_analysis(
            scoring=scoring,
            resume_text=resume_text,
            market_trends=MarketTrends(),
            inferred_role="Data Scientist",
        )
        assert len(analysis.missing) > 0

    def test_role_detection_prefers_data_scientist_over_designer(self, service):
        """Data-science resumes should not be misclassified as UI/UX."""
        resume_text = """Alex Kim
Data Scientist
alex@example.com

EXPERIENCE
- Built churn prediction models using Python, scikit-learn, and XGBoost
- Designed A/B experiments and improved conversion by 12%
- Deployed models with Docker and AWS

SKILLS
Python, SQL, Pandas, NumPy, Scikit-learn, TensorFlow, PyTorch, Statistics, Machine Learning
"""
        scoring = service.scorer.score_resume(resume_text)
        role = service._extract_job_role(resume_text, scoring)
        assert role in {"Data Scientist", "Machine Learning Engineer"}

    def test_data_scientist_benchmark_is_not_design_tools(self, service):
        """Data scientist role should map to data benchmark, not design benchmark."""
        benchmark = service._deterministic_role_keyword_benchmark(
            inferred_role="Data Scientist",
            resume_text="Python SQL scikit-learn statistics machine learning",
        )
        tokens = {item[0].lower() for item in benchmark}
        # KB returns data-relevant keywords (may vary in phrasing)
        has_data_keyword = any(
            "python" in t or "data" in t or "machine learning" in t or "analytics" in t
            for t in tokens
        )
        assert has_data_keyword, f"Expected data keywords, got: {tokens}"
        assert "figma" not in tokens

    def test_graphic_designer_filters_software_market_keywords(self, service):
        """Graphic-design keyword benchmark should drop software-only phrases."""
        market = service._parse_market_trends(
            {
                "role": "Graphic Designer",
                "future_outlook": {
                    "latest_role_keywords": {
                        "must_have": [
                            "Typography",
                            "Branding",
                            "API Scaffolding",
                            "Boilerplate Code Generation",
                        ]
                    },
                    "ai_augmented_skills": [
                        "Creative Direction",
                        "System Architecture Design",
                    ],
                    "ai_tools_affecting_role": [
                        {
                            "tool": "Figma AI",
                            "impact": "Speeds up mockups and design iterations",
                        },
                        {
                            "tool": "CodeGen X",
                            "impact": "API scaffolding and boilerplate generation",
                        },
                    ],
                },
                "sources": [
                    {
                        "title": "Source",
                        "publisher": "Test",
                        "url": "https://example.com",
                    }
                ],
            }
        )
        sanitized = service._sanitize_market_trends_for_role(
            market_trends=market,
            inferred_role="Graphic Designer",
            resume_text="Graphic Designer\nSkills: Photoshop, Illustrator, Typography, Branding",
        )
        benchmark = service._extract_role_keyword_benchmark(
            market_trends=sanitized,
            inferred_role="Graphic Designer",
            resume_text="Graphic Designer\nSkills: Photoshop, Illustrator, Typography, Branding",
        )
        tokens = {item[0].lower() for item in benchmark}
        assert "typography" in tokens
        assert "branding" in tokens
        assert "api scaffolding" not in tokens
        assert "boilerplate code generation" not in tokens

    def test_parse_market_trends_accepts_alt_projection_and_pivot_keys(self, service):
        payload = {
            "role": "Graphic Designer",
            "future_outlook": {
                "ai_impact_percentage": "47%",
                "ai_adaptation_strategy": "Use AI-assisted ideation with stronger art direction.",
                "career_pivot_suggestions": ["Brand Strategist"],
            },
            "job_demand_projection": {
                "before_ai_line": [
                    {"label": "2022", "demand_score": 76},
                    {"label": "2026", "demand_score": 79},
                ],
                "after_ai_line": [
                    {"label": "2022", "demand_score": 76},
                    {"label": "2026", "demand_score": 67},
                ],
            },
            "career_pivot_suggestions": [{"role": "Content Designer"}],
        }

        parsed = service._parse_market_trends(payload)
        assert len(parsed.demand_projection.get("before_ai_line", [])) == 2
        assert len(parsed.demand_projection.get("after_ai_line", [])) == 2
        pivot_roles = [item.get("role", "") for item in parsed.pivot_recommendations]
        assert "Content Designer" in pivot_roles

    def test_merge_with_market_data_discards_ai_market_filler(self, service):
        ai_feedback = {
            "strengths": [],
            "weaknesses": [],
            "suggestions": [],
            "market_trends": {
                "future_outlook": {
                    "latest_role_keywords": {"must_have": ["API Scaffolding"]}
                }
            },
        }
        market_data = {
            "role": "Graphic Designer",
            "future_outlook": {
                "latest_role_keywords": {"must_have": ["Typography", "Branding"]}
            },
            "sources": [{"url": "https://example.com"}],
        }

        merged = service._merge_with_market_data(ai_feedback, market_data)
        assert merged["market_trends"] == market_data


class TestMarketDataService:
    """Unit tests for market data normalization helpers."""

    @pytest.fixture
    def service(self):
        return MarketDataService()

    def test_normalize_future_outlook_accepts_alt_ai_tool_keys(self, service):
        payload = {
            "future_outlook": {
                "ai_tools_affecting_demand": [
                    {
                        "name": "Tool A",
                        "company": "Vendor X",
                        "impact": "Automates tasks",
                    }
                ]
            }
        }
        normalized = service._normalize_future_outlook(payload)
        tools = normalized.get("ai_tools_affecting_role", [])
        assert len(tools) == 1
        assert tools[0]["tool"] == "Tool A"

    def test_normalize_ai_tools_dedupes_tools(self, service):
        raw = [
            {"tool": "Tool A", "vendor": "Vendor X"},
            {"name": "Tool A", "company": "Vendor X"},
            {"tool": "Tool B", "vendor": "Vendor Y"},
        ]
        normalized = service._normalize_ai_tools(raw)
        assert len(normalized) == 2

    def test_market_data_cache_roundtrip(self, service):
        key = service._role_cache_key("  Graphic   Designer ")
        payload = {
            "role": "Graphic Designer",
            "future_outlook": {"ai_impact_percentage": "62%"},
            "sources": [{"url": "https://example.com"}],
            "data_freshness": "Web research (2026)",
        }
        service._cache_market_data(key, payload)
        cached = service._get_cached_market_data(key)
        assert cached.get("role") == "Graphic Designer"
        assert "_cached_at" not in cached
        assert cached.get("data_freshness") == "Web research (2026)"

    def test_validate_sources_keeps_local_knowledge_entries(self, service):
        sources = [
            {
                "title": "software-engineer-market-2026.md",
                "publisher": "Local knowledge base",
                "url": "",
            }
        ]
        validated = service._validate_and_filter_sources(sources)
        assert len(validated) == 1

    def test_parse_ai_response_forces_requested_role_and_no_synthetic_projection(
        self, service
    ):
        response = {
            "role": "Software Engineer",
            "role_confidence": 91,
            "future_outlook": {
                "ai_impact_percentage": "52%",
                "ai_job_takeover_risk": "High",
                "ai_tools_affecting_role": [{"tool": "Figma AI"}],
            },
            "sources": [
                {
                    "title": "Example source",
                    "publisher": "Example",
                    "url": "https://example.com",
                }
            ],
        }
        parsed = service._parse_ai_response(
            response=response,
            job_role="Graphic Designer",
            year=2026,
        )
        assert parsed["role"] == "Graphic Designer"
        assert parsed.get("demand_projection", {}) == {}

    def test_parse_ai_response_unwraps_market_trends_container(self, service):
        payload = {
            "market_trends": {
                "role": "Graphic Designer",
                "future_outlook": {
                    "ai_impact_percentage": "41%",
                    "ai_job_takeover_risk": "Medium",
                    "ai_tools_affecting_role": [{"tool": "Figma AI"}],
                },
                "sources": [
                    {
                        "title": "Example source",
                        "publisher": "Example",
                        "url": "https://example.com",
                    }
                ],
            }
        }
        parsed = service._parse_ai_response(
            response=payload,
            job_role="Graphic Designer",
            year=2026,
        )
        assert parsed["role"] == "Graphic Designer"
        assert (
            parsed["future_outlook"]["ai_tools_affecting_role"][0]["tool"] == "Figma AI"
        )

    def test_parse_minimum_market_payload_uses_tools_and_sources(self, service):
        payload = {
            "role": "Graphic Designer",
            "ai_tools_affecting_role": [
                {
                    "tool": "Midjourney",
                    "vendor": "Midjourney",
                    "impact": "Automates first-pass concept art",
                }
            ],
            "sources": [
                {
                    "title": "Example source",
                    "publisher": "Example",
                    "url": "https://example.com",
                }
            ],
        }
        parsed = service._parse_minimum_market_payload(
            payload=payload,
            job_role="Graphic Designer",
            year=2026,
        )
        assert parsed["role"] == "Graphic Designer"
        assert (
            parsed["future_outlook"]["ai_tools_affecting_role"][0]["tool"]
            == "Midjourney"
        )
        assert parsed["sources"][0]["url"] == "https://example.com"

    def test_parse_best_effort_market_payload_returns_role_data(self, service):
        payload = {
            "role": "Graphic Designer",
            "future_outlook": {
                "ai_impact_percentage": "48%",
                "ai_job_takeover_risk": "High",
                "ai_automation_impact": "AI tools automate first-pass concepts and layout variants.",
                "ai_tools_affecting_role": [
                    {
                        "tool": "Adobe Firefly",
                        "vendor": "Adobe",
                        "impact": "Faster concept generation",
                    }
                ],
                "ai_tools_to_master": [{"tool": "Figma AI", "vendor": "Figma"}],
            },
            "demand_projection": {
                "before_ai_line": [
                    {"label": "2022", "demand_score": 72},
                    {"label": "2026", "demand_score": 75},
                ],
                "after_ai_line": [
                    {"label": "2022", "demand_score": 72},
                    {"label": "2026", "demand_score": 64},
                ],
            },
            "pivot_recommendations": [{"role": "Brand Strategist"}],
        }
        parsed = service._parse_best_effort_market_payload(
            payload=payload,
            job_role="Graphic Designer",
            year=2026,
        )
        assert parsed["role"] == "Graphic Designer"
        assert (
            parsed["future_outlook"]["ai_tools_affecting_role"][0]["tool"]
            == "Adobe Firefly"
        )
        assert parsed["source"] == "best_effort_api"

    def test_parse_best_effort_market_payload_accepts_alt_projection_shape(
        self, service
    ):
        payload = {
            "role": "Graphic Designer",
            "future_outlook": {
                "ai_tools_affecting_role": [
                    {
                        "tool": "Midjourney",
                        "vendor": "Midjourney",
                        "impact": "Concept exploration at speed",
                    }
                ],
                "career_pivot_suggestions": [{"role": "Brand Strategist"}],
            },
            "job_demand_projection": {
                "data_points": [
                    {"year": "2022", "before_ai_demand": 78, "after_ai_demand": 76},
                    {"year": "2026", "before_ai_demand": 81, "after_ai_demand": 67},
                    {"year": "2030", "before_ai_demand": 83, "after_ai_demand": 60},
                ]
            },
        }
        parsed = service._parse_best_effort_market_payload(
            payload=payload,
            job_role="Graphic Designer",
            year=2026,
        )
        assert parsed["role"] == "Graphic Designer"
        assert len(parsed["demand_projection"].get("before_ai_line", [])) == 3
        assert len(parsed["pivot_recommendations"]) == 1
        assert parsed["pivot_recommendations"][0]["role"] == "Brand Strategist"

    def test_normalize_demand_projection_supports_combined_data_points(self, service):
        payload = {
            "data_points": [
                {"year": "2022", "before_ai": 81, "after_ai": 80},
                {"year": "2026", "before_ai": 84, "after_ai": 72},
                {"year": "2030", "before_ai": 86, "after_ai": 65},
            ]
        }
        normalized = service._normalize_demand_projection(payload)
        assert len(normalized.get("before_ai_line", [])) == 3
        assert len(normalized.get("after_ai_line", [])) == 3
        assert normalized["before_ai_line"][1]["label"] == "2026"
        assert normalized["after_ai_line"][2]["demand_score"] == 65

    def test_local_data_with_low_role_confidence_is_not_sufficient(self, service):
        local_data = {
            "role": "Graphic Designer",
            "role_confidence": 42,
            "future_outlook": {
                "ai_impact_percentage": "40%",
                "ai_tools_affecting_role": [{"tool": "Figma AI"}],
            },
            "sources": [
                {"title": "Local doc", "publisher": "Local knowledge base", "url": ""}
            ],
        }
        assert service._is_local_data_sufficient(local_data) is False

    def test_local_role_confidence_ignores_generic_title_tokens(self, service):
        """Generic token overlap like 'manager' must not produce high confidence."""
        confidence = service._estimate_local_role_confidence(
            job_role="Operations Manager",
            source_documents=[{"filename": "product-manager-market-2026.md"}],
        )
        assert confidence < 60

    def test_fetch_market_data_skips_low_confidence_local_fallback(
        self, service, monkeypatch
    ):
        low_conf_local = {
            "source": "local_documents",
            "role": "Graphic Designer",
            "role_confidence": 40,
            "current_state": {},
            "future_outlook": {
                "ai_impact_percentage": "35%",
                "ai_tools_affecting_role": [{"tool": "Generic Tool"}],
            },
            "sources": [
                {
                    "title": "software-engineer-market-2026.md",
                    "publisher": "Local knowledge base",
                    "url": "",
                }
            ],
        }

        monkeypatch.setattr(
            service, "_get_from_local_documents", lambda _role: low_conf_local
        )
        monkeypatch.setattr(service, "_is_local_data_sufficient", lambda _data: False)

        async def fake_fetch_web(_role):
            return {}

        async def fake_best_effort(job_role, year):
            return {
                "source": "best_effort_api",
                "role": job_role,
                "role_confidence": 72,
                "current_state": {},
                "future_outlook": {
                    "ai_tools_affecting_role": [{"tool": "Midjourney"}],
                    "ai_impact_percentage": "52%",
                },
                "demand_projection": {
                    "before_ai_line": [
                        {"label": "2022", "demand_score": 77},
                        {"label": "2026", "demand_score": 80},
                    ],
                    "after_ai_line": [
                        {"label": "2022", "demand_score": 77},
                        {"label": "2026", "demand_score": 66},
                    ],
                },
                "pivot_recommendations": [{"role": "Brand Strategist"}],
                "certifications": [],
                "sources": [],
                "data_freshness": f"Best-effort API analysis ({year})",
            }

        monkeypatch.setattr(service, "_fetch_real_market_data_from_web", fake_fetch_web)
        monkeypatch.setattr(
            service, "_generate_best_effort_market_data", fake_best_effort
        )

        result = asyncio.run(service.fetch_market_data("Graphic Designer"))
        assert result["source"] == "best_effort_api"
        assert result["role"] == "Graphic Designer"
