"""Tests for archetype_service.py"""

import pytest
from app.services.archetype_service import ArchetypeService


class TestArchetypeService:
    def setup_method(self):
        self.service = ArchetypeService()

    def test_detect_platform_infra(self):
        jd = "Senior Platform Engineer - Build and maintain Kubernetes clusters, CI/CD pipelines, and infrastructure automation. Experience with Terraform, Docker, and cloud platforms required."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "PLATFORM_INFRA"

    def test_detect_agentic_ml(self):
        jd = "ML Engineer - Design and implement LLM-powered agents, fine-tune models, build RAG pipelines. Experience with PyTorch, transformers, and vector databases."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "AGENTIC_ML"

    def test_detect_product_management(self):
        jd = "Senior Product Manager - Own product roadmap, define KPIs, work with engineering on feature prioritization. Experience with A/B testing and user research."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "PRODUCT_MANAGEMENT"

    def test_detect_solutions_architect(self):
        jd = "Solutions Architect - Pre-sales technical consulting, system integration design, customer-facing architecture reviews. AWS/Azure certification preferred."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "SOLUTIONS_ARCHITECT"

    def test_detect_field_developer_engineer(self):
        jd = "Developer Advocate - Build sample apps, write technical docs, present at conferences. Enable developers to adopt our API platform."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "FIELD_DEVELOPER_ENGINEER"

    def test_detect_transformation(self):
        jd = "VP of Engineering Transformation - Modernize legacy systems, scale engineering organization from 20 to 100, implement agile practices across teams."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result == "TRANSFORMATION"

    def test_get_archetype_config(self):
        config = self.service.get_archetype_config("PLATFORM_INFRA")
        assert "resume_emphasis" in config
        assert "interview_focus" in config
        assert "scoring_weights" in config

    def test_unknown_jd_defaults_to_valid_archetype(self):
        jd = "We need someone to do stuff with computers."
        result = self.service.detect_archetype_from_keywords(jd)
        assert result in [
            "PLATFORM_INFRA", "AGENTIC_ML", "PRODUCT_MANAGEMENT",
            "SOLUTIONS_ARCHITECT", "FIELD_DEVELOPER_ENGINEER", "TRANSFORMATION"
        ]
