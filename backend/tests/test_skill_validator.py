"""Tests for skill_validator service."""

import pytest
from app.services.skill_validator import (
    generate_skill_variations,
    validate_missing_skills,
    categorize_keywords,
)


class TestGenerateSkillVariations:
    def test_javascript_variations(self):
        variations = generate_skill_variations("javascript")
        assert "js" in variations
        assert "ecmascript" in variations
        assert "javascript" in variations

    def test_node_variations(self):
        variations = generate_skill_variations("node.js")
        assert "nodejs" in variations
        assert "node" in variations

    def test_kubernetes_variations(self):
        variations = generate_skill_variations("kubernetes")
        assert "k8s" in variations

    def test_unknown_skill_returns_self_and_basic_variants(self):
        variations = generate_skill_variations("fastapi")
        assert "fastapi" in variations

    def test_case_insensitive(self):
        variations = generate_skill_variations("TypeScript")
        assert "typescript" in variations
        assert "ts" in variations


class TestValidateMissingSkills:
    def test_removes_skill_present_in_resume(self):
        resume = "I am proficient in JavaScript and React."
        missing = ["JavaScript", "Python"]
        result = validate_missing_skills(missing, resume)
        assert "JavaScript" not in result
        assert "Python" in result

    def test_removes_skill_variation(self):
        resume = "Built microservices using NodeJS and deployed on K8s."
        missing = ["Node.js", "Kubernetes", "Rust"]
        result = validate_missing_skills(missing, resume)
        assert "Node.js" not in result
        assert "Kubernetes" not in result
        assert "Rust" in result

    def test_case_insensitive_matching(self):
        resume = "Experience with postgresql and docker containers."
        missing = ["PostgreSQL", "Docker", "Terraform"]
        result = validate_missing_skills(missing, resume)
        assert "PostgreSQL" not in result
        assert "Docker" not in result
        assert "Terraform" in result

    def test_empty_missing_returns_empty(self):
        result = validate_missing_skills([], "some resume text")
        assert result == []

    def test_partial_word_not_matched(self):
        resume = "Used reactive programming patterns."
        missing = ["React"]
        result = validate_missing_skills(missing, resume)
        # "reactive" should NOT match "React" — we need word boundary awareness
        assert "React" in result


class TestCategorizeKeywords:
    def test_basic_categorization(self):
        keywords = ["Python", "Docker", "Agile", "AWS", "Leadership"]
        categories = categorize_keywords(keywords)
        # Should return a dict with category keys
        assert isinstance(categories, dict)
        # All keywords should appear in some category
        all_categorized = []
        for kws in categories.values():
            all_categorized.extend(kws)
        assert set(keywords).issubset(set(all_categorized))

    def test_empty_input(self):
        categories = categorize_keywords([])
        assert isinstance(categories, dict)


class TestMatcherIntegration:
    """Test that matcher uses skill_validator to filter false positives."""

    def test_matcher_filters_false_positives(self):
        """Verify that skills present in resume are removed from missing_skills."""
        from app.services.skill_validator import validate_missing_skills

        resume_text = """
        John Doe - Software Engineer
        Skills: Python, JavaScript, React, Node.js, PostgreSQL, Docker
        Experience: Built REST APIs with FastAPI, deployed on AWS using Kubernetes.
        """
        missing_from_llm = [
            "JavaScript",   # FALSE POSITIVE — clearly in resume
            "Node.js",      # FALSE POSITIVE — clearly in resume
            "Terraform",    # Genuinely missing
            "GraphQL",      # Genuinely missing
            "K8s",          # FALSE POSITIVE — Kubernetes is there
        ]
        validated = validate_missing_skills(missing_from_llm, resume_text)
        assert "JavaScript" not in validated
        assert "Node.js" not in validated
        assert "K8s" not in validated  # variation of Kubernetes
        assert "Terraform" in validated
        assert "GraphQL" in validated
