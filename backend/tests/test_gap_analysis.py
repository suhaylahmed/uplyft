"""
Tests for the gap analysis pipeline:
  - GapAnalysis / MatchResult Pydantic schema validation
  - Catalog lookup & credibility checks
  - Matcher enrichment logic
  - Output count / quality constraints
"""

import pytest
from app.schemas.models import (
    GapAnalysis, GapSkill, GapCertification, GapProject, GapResource,
    MatchResult,
)
from app.services.gap_catalog import (
    lookup_skill, lookup_skills_batch, is_credible_url,
    get_all_certifications, SKILLS_CATALOG, CREDIBLE_DOMAINS,
)
from app.services.matcher import MatcherService


# ─── Catalog tests ───────────────────────────────────────────────────────────

class TestCatalogLookup:
    def test_exact_match(self):
        entry = lookup_skill("Python")
        assert entry is not None
        assert entry.skill == "Python"
        assert len(entry.resources) > 0

    def test_case_insensitive(self):
        entry = lookup_skill("python")
        assert entry is not None
        assert entry.skill == "Python"

    def test_alias_match(self):
        entry = lookup_skill("NLP")
        assert entry is not None
        assert entry.skill == "Natural Language Processing"

    def test_alias_llm(self):
        entry = lookup_skill("LLM")
        assert entry is not None
        assert entry.skill == "LLMs"

    def test_alias_k8s(self):
        entry = lookup_skill("K8s")
        assert entry is not None
        assert entry.skill == "Kubernetes"

    def test_batch_lookup(self):
        results = lookup_skills_batch(["Python", "NLP", "not_a_skill"])
        assert results["Python"] is not None
        assert results["NLP"] is not None
        assert results["not_a_skill"] is None

    def test_unknown_skill(self):
        assert lookup_skill("xyzzy_fake_skill_99") is None

    def test_catalog_coverage(self):
        """Catalog must cover at least 25 skills."""
        assert len(SKILLS_CATALOG) >= 25

    def test_all_certifications(self):
        certs = get_all_certifications()
        assert len(certs) >= 5
        for c in certs:
            assert c.name
            assert c.provider
            assert c.url
            assert c.updated_year >= 2024


class TestCredibleURLs:
    def test_credible_python_org(self):
        assert is_credible_url("https://docs.python.org/3/") is True

    def test_credible_coursera(self):
        assert is_credible_url("https://www.coursera.org/specializations/python") is True

    def test_credible_aws(self):
        assert is_credible_url("https://docs.aws.amazon.com/lambda/") is True

    def test_credible_subdomain(self):
        assert is_credible_url("https://learn.microsoft.com/azure/") is True

    def test_non_credible_random_blog(self):
        assert is_credible_url("https://random-blog-xyz.com/tutorial") is False

    def test_empty_url(self):
        assert is_credible_url("") is False

    def test_none_url(self):
        assert is_credible_url(None) is False

    def test_credible_domains_not_empty(self):
        assert len(CREDIBLE_DOMAINS) >= 30


# ─── Schema validation tests ────────────────────────────────────────────────

class TestGapAnalysisSchema:
    def test_structured_skills(self):
        """Accept new structured skill format."""
        ga = GapAnalysis(skills=[
            {"skill": "TensorFlow", "tier": "core", "priority": "Critical", "why": "Required in JD"},
        ])
        assert len(ga.skills) == 1
        assert ga.skills[0].skill == "TensorFlow"
        assert ga.skills[0].tier == "core"

    def test_flat_string_skills_backward_compat(self):
        """Old flat-string format must still work."""
        ga = GapAnalysis(skills=["Python", "Java", "Go"])
        assert len(ga.skills) == 3
        assert ga.skills[0].skill == "Python"

    def test_structured_certifications(self):
        ga = GapAnalysis(certifications=[
            {"name": "AWS SAA", "provider": "AWS", "url": "https://aws.amazon.com/certification/", "why": "Top cloud cert"},
        ])
        assert ga.certifications[0].name == "AWS SAA"
        assert ga.certifications[0].provider == "AWS"

    def test_flat_string_certs_backward_compat(self):
        ga = GapAnalysis(certifications=["AWS SAA", "TF Developer"])
        assert len(ga.certifications) == 2
        assert ga.certifications[0].name == "AWS SAA"

    def test_structured_projects(self):
        ga = GapAnalysis(projects=[
            {"name": "Chatbot", "description": "Build a RAG chatbot", "skills_demonstrated": ["LLMs", "RAG"], "tools": ["LangChain"]},
        ])
        assert ga.projects[0].name == "Chatbot"
        assert "LLMs" in ga.projects[0].skills_demonstrated

    def test_flat_string_projects_backward_compat(self):
        ga = GapAnalysis(projects=["Project A", "Project B"])
        assert len(ga.projects) == 2
        assert ga.projects[0].name == "Project A"

    def test_structured_resources(self):
        ga = GapAnalysis(resources=[
            {"name": "PyTorch Docs", "url": "https://pytorch.org/tutorials/", "resource_type": "official_docs", "provider": "PyTorch"},
        ])
        assert ga.resources[0].name == "PyTorch Docs"
        assert ga.resources[0].resource_type == "official_docs"

    def test_old_resource_format_with_title_and_type(self):
        """Old format used 'title' + 'type' instead of 'name' + 'resource_type'."""
        ga = GapAnalysis(resources=[
            {"title": "Some Course", "url": "https://coursera.org/foo", "type": "course"},
        ])
        assert ga.resources[0].name == "Some Course"
        assert ga.resources[0].resource_type == "course"

    def test_flat_string_resources_backward_compat(self):
        ga = GapAnalysis(resources=["Resource A"])
        assert ga.resources[0].name == "Resource A"


class TestMatchResultSchema:
    def test_ats_keywords_as_strings(self):
        """ats_keywords should accept plain strings."""
        result = MatchResult(
            match_score=70,
            matched_skills=["Python"],
            missing_skills=["Java"],
            gap_analysis=GapAnalysis(),
            ats_keywords=["Python", "Machine Learning", "SQL"],
            resume_rewrite="test",
            cover_letter="test",
        )
        assert result.ats_keywords == ["Python", "Machine Learning", "SQL"]

    def test_ats_keywords_as_dicts(self):
        """ats_keywords should also accept dicts (LLM sometimes returns them)."""
        result = MatchResult(
            match_score=70,
            matched_skills=[],
            missing_skills=[],
            gap_analysis=GapAnalysis(),
            ats_keywords=[
                {"keyword": "Python", "context": "Skills"},
                {"keyword": "SQL", "context": "Experience"},
            ],
            resume_rewrite="test",
            cover_letter="test",
        )
        assert result.ats_keywords == ["Python", "SQL"]


# ─── Matcher enrichment tests ───────────────────────────────────────────────

class TestMatcherEnrichment:
    """Test the static enrichment methods on MatcherService."""

    def test_enrich_skills_from_dicts(self):
        raw = [{"skill": "Python", "tier": "core", "priority": "High", "why": "Needed"}]
        enriched = MatcherService._enrich_skills(raw)
        assert len(enriched) == 1
        assert enriched[0]["skill"] == "Python"
        assert enriched[0]["tier"] == "core"

    def test_enrich_skills_from_strings(self):
        raw = ["Docker", "Kubernetes"]
        enriched = MatcherService._enrich_skills(raw)
        assert len(enriched) == 2
        assert enriched[0]["skill"] == "Docker"

    def test_enrich_skills_uses_catalog_tier(self):
        raw = [{"skill": "Docker"}]
        enriched = MatcherService._enrich_skills(raw)
        # Docker is in catalog with a specific tier
        assert enriched[0]["tier"] is not None

    def test_enrich_certs_deduplicates(self):
        raw = [
            {"name": "AWS SAA", "provider": "AWS"},
            {"name": "AWS SAA", "provider": "AWS"},
        ]
        enriched = MatcherService._enrich_certifications(raw)
        assert len(enriched) == 1

    def test_enrich_certs_strips_bad_url(self):
        raw = [{"name": "Fake Cert", "url": "https://fake-cert-mill.xyz/buy"}]
        enriched = MatcherService._enrich_certifications(raw)
        assert enriched[0]["url"] == ""

    def test_enrich_certs_keeps_good_url(self):
        raw = [{"name": "AWS SAA", "url": "https://aws.amazon.com/certification/"}]
        enriched = MatcherService._enrich_certifications(raw)
        assert "aws.amazon.com" in enriched[0]["url"]

    def test_enrich_resources_adds_catalog(self):
        """Resources for missing skills should be pulled from catalog."""
        enriched = MatcherService._enrich_resources([], ["Python"])
        assert len(enriched) > 0
        # Should include catalog resources for Python
        urls = [r["url"] for r in enriched]
        assert any("python" in u.lower() for u in urls if u)

    def test_enrich_resources_strips_bad_urls(self):
        raw = [{"name": "Bad Resource", "url": "https://spam-site.xyz/ml"}]
        enriched = MatcherService._enrich_resources(raw, [])
        for r in enriched:
            if r["name"] == "Bad Resource":
                assert r["url"] == ""

    def test_enrich_resources_no_duplicates(self):
        """Same URL should not appear twice."""
        raw = [
            {"name": "Python Docs", "url": "https://docs.python.org/3/"},
        ]
        enriched = MatcherService._enrich_resources(raw, ["Python"])
        urls = [r["url"] for r in enriched if r["url"]]
        assert len(urls) == len(set(urls))

    def test_enrich_projects_preserves_fields(self):
        raw = [{"name": "Chat App", "description": "Build it", "tools": ["React"], "why": "Shows skill"}]
        enriched = MatcherService._enrich_projects(raw)
        assert enriched[0]["name"] == "Chat App"
        assert enriched[0]["tools"] == ["React"]
        assert enriched[0]["why"] == "Shows skill"


# ─── Quality gate tests ─────────────────────────────────────────────────────

class TestQualityGates:
    """Verify that catalog entries meet quality standards."""

    def test_all_catalog_resources_have_credible_urls(self):
        for skill_name, entry in SKILLS_CATALOG.items():
            for res in entry.resources:
                assert is_credible_url(res.url), (
                    f"Non-credible URL in catalog for skill '{skill_name}': {res.url}"
                )

    def test_all_catalog_certs_have_credible_urls(self):
        for skill_name, entry in SKILLS_CATALOG.items():
            for cert in entry.certifications:
                assert is_credible_url(cert.url), (
                    f"Non-credible cert URL for '{skill_name}': {cert.url}"
                )

    def test_catalog_resources_updated_recently(self):
        for skill_name, entry in SKILLS_CATALOG.items():
            for res in entry.resources:
                assert res.updated_year >= 2024, (
                    f"Outdated resource for '{skill_name}': {res.name} ({res.updated_year})"
                )

    def test_catalog_certs_updated_recently(self):
        for cert in get_all_certifications():
            assert cert.updated_year >= 2024, (
                f"Outdated cert: {cert.name} ({cert.updated_year})"
            )
