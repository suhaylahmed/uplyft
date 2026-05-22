"""
Comprehensive tests for the enhanced gap analysis system.

Tests cover:
- Catalog data quality and coverage
- Structured extraction from JD and resume
- Gap detection accuracy
- Count enforcement
- Credibility validation
- Ranking and ordering
"""

import pytest
from typing import List, Dict, Any

from app.services.enhanced_gap_catalog import (
    SKILLS_CATALOG,
    DOMAIN_SKILLS,
    CREDIBLE_DOMAINS,
    SKILL_ALIASES,
    lookup_skill,
    lookup_skills_batch,
    get_skills_by_domain,
    is_credible_url,
    get_all_certifications,
    get_all_projects,
    get_resources_for_skills,
    get_catalog_stats,
    CatalogSkillEntry,
    CatalogCertification,
    CatalogResource,
    SkillTier,
    ResourceType,
)
from app.services.enhanced_gap_analyzer import (
    EnhancedGapAnalyzer,
    analyze_gaps,
    GapConfig,
    GapSkill,
    GapCertification,
    GapProject,
    GapResource,
    get_gap_analysis_stats,
)


# ═══════════════════════════════════════════════════════════════════════════════
# CATALOG QUALITY TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestCatalogCoverage:
    """Verify catalog has sufficient coverage."""
    
    def test_minimum_skill_count(self):
        """Catalog should have at least 40 skills."""
        assert len(SKILLS_CATALOG) >= 40, f"Catalog has only {len(SKILLS_CATALOG)} skills"
    
    def test_minimum_certifications(self):
        """Catalog should have at least 20 certifications."""
        certs = get_all_certifications()
        assert len(certs) >= 20, f"Catalog has only {len(certs)} certifications"
    
    def test_minimum_projects(self):
        """Catalog should have at least 50 projects."""
        projects = get_all_projects()
        assert len(projects) >= 50, f"Catalog has only {len(projects)} projects"
    
    def test_domain_coverage(self):
        """Catalog should cover key domains."""
        required_domains = ["Programming", "ML", "Web", "Cloud", "DevOps", "Data"]
        for domain in required_domains:
            skills = get_skills_by_domain(domain)
            assert len(skills) >= 3, f"Domain '{domain}' has only {len(skills)} skills"
    
    def test_tier_distribution(self):
        """Skills should have appropriate tier distribution."""
        core_count = sum(1 for s in SKILLS_CATALOG.values() if s.tier == SkillTier.CORE)
        role_specific_count = sum(1 for s in SKILLS_CATALOG.values() if s.tier == SkillTier.ROLE_SPECIFIC)
        
        assert core_count >= 15, f"Only {core_count} core skills"
        assert role_specific_count >= 10, f"Only {role_specific_count} role-specific skills"


class TestCatalogDataQuality:
    """Verify catalog data quality."""
    
    def test_all_skills_have_name(self):
        """Every skill must have a name."""
        for key, entry in SKILLS_CATALOG.items():
            assert entry.skill, f"Skill '{key}' missing name"
    
    def test_all_certifications_have_required_fields(self):
        """All certifications must have name, provider, URL."""
        for skill_key, entry in SKILLS_CATALOG.items():
            for cert in entry.certifications:
                assert cert.name, f"Cert for '{skill_key}' missing name"
                assert cert.provider, f"Cert '{cert.name}' missing provider"
                assert cert.url, f"Cert '{cert.name}' missing URL"
    
    def test_all_resources_have_required_fields(self):
        """All resources must have name, URL, type, provider."""
        for skill_key, entry in SKILLS_CATALOG.items():
            for res in entry.resources:
                assert res.name, f"Resource for '{skill_key}' missing name"
                assert res.url, f"Resource '{res.name}' missing URL"
                assert res.resource_type, f"Resource '{res.name}' missing type"
                assert res.provider, f"Resource '{res.name}' missing provider"
    
    def test_all_urls_are_credible(self):
        """All URLs in catalog must be from credible domains."""
        for skill_key, entry in SKILLS_CATALOG.items():
            # Check certification URLs
            for cert in entry.certifications:
                if cert.url:
                    assert is_credible_url(cert.url), (
                        f"Non-credible cert URL for '{skill_key}': {cert.url}"
                    )
            # Check resource URLs
            for res in entry.resources:
                if res.url:
                    assert is_credible_url(res.url), (
                        f"Non-credible resource URL for '{skill_key}': {res.url}"
                    )
    
    def test_certifications_are_current(self):
        """All certifications should be updated in 2024+."""
        for skill_key, entry in SKILLS_CATALOG.items():
            for cert in entry.certifications:
                assert cert.updated_year >= 2024, (
                    f"Outdated cert '{cert.name}': {cert.updated_year}"
                )
    
    def test_resources_are_current(self):
        """All resources should be updated in 2024+."""
        for skill_key, entry in SKILLS_CATALOG.items():
            for res in entry.resources:
                assert res.updated_year >= 2024, (
                    f"Outdated resource '{res.name}': {res.updated_year}"
                )


class TestCatalogLookup:
    """Test skill lookup functionality."""
    
    def test_exact_match(self):
        """Should find exact skill match."""
        entry = lookup_skill("Python")
        assert entry is not None
        assert entry.skill == "Python"
    
    def test_case_insensitive_match(self):
        """Should match regardless of case."""
        entry_lower = lookup_skill("python")
        entry_upper = lookup_skill("PYTHON")
        assert entry_lower is not None
        assert entry_upper is not None
        assert entry_lower.skill == entry_upper.skill
    
    def test_alias_resolution(self):
        """Should resolve common aliases."""
        aliases_to_test = [
            ("py", "Python"),
            ("js", "JavaScript"),
            ("ml", "Machine Learning"),
            ("k8s", "Kubernetes"),
            ("gcp", "Google Cloud"),
        ]
        for alias, expected in aliases_to_test:
            entry = lookup_skill(alias)
            assert entry is not None, f"Failed to resolve alias: {alias}"
            assert entry.skill == expected, f"Alias '{alias}' resolved to '{entry.skill}', expected '{expected}'"
    
    def test_batch_lookup(self):
        """Should support batch lookups."""
        skills = ["Python", "NLP", "not_a_skill_xyz"]
        results = lookup_skills_batch(skills)
        assert results["Python"] is not None
        assert results["NLP"] is not None
        assert results["not_a_skill_xyz"] is None
    
    def test_unknown_skill_returns_none(self):
        """Unknown skills should return None."""
        entry = lookup_skill("xyz_nonexistent_skill_12345")
        assert entry is None


class TestCredibleDomains:
    """Test URL credibility checking."""
    
    @pytest.mark.parametrize("url,expected", [
        ("https://docs.python.org/3/", True),
        ("https://www.coursera.org/specializations/python", True),
        ("https://aws.amazon.com/certification/", True),
        ("https://cloud.google.com/docs", True),
        ("https://learn.microsoft.com/azure/", True),
        ("https://pytorch.org/tutorials/", True),
        ("https://huggingface.co/learn", True),
        ("https://random-blog-xyz.com/tutorial", False),
        ("https://spam-site.com/course", False),
        ("", False),
        (None, False),
    ])
    def test_url_credibility(self, url, expected):
        """Should correctly identify credible vs non-credible URLs."""
        assert is_credible_url(url) == expected
    
    def test_credible_domains_list_not_empty(self):
        """Credible domains list should be populated."""
        assert len(CREDIBLE_DOMAINS) >= 50


# ═══════════════════════════════════════════════════════════════════════════════
# GAP ANALYZER TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestGapAnalyzerConfig:
    """Test analyzer configuration."""
    
    def test_count_requirements(self):
        """Verify count requirements are set."""
        assert GapConfig.MIN_SKILLS == 12
        assert GapConfig.MAX_SKILLS == 30
        assert GapConfig.MIN_CERTIFICATIONS == 8
        assert GapConfig.MAX_CERTIFICATIONS == 15
        assert GapConfig.MIN_PROJECTS == 6
        assert GapConfig.MAX_PROJECTS == 12
        assert GapConfig.MIN_RESOURCES == 10
        assert GapConfig.MAX_RESOURCES == 20
    
    def test_priority_weights(self):
        """Verify priority weights are set."""
        assert GapConfig.PRIORITY_WEIGHTS["Critical"] > GapConfig.PRIORITY_WEIGHTS["High"]
        assert GapConfig.PRIORITY_WEIGHTS["High"] > GapConfig.PRIORITY_WEIGHTS["Medium"]
    
    def test_tier_weights(self):
        """Verify tier weights are set."""
        assert GapConfig.TIER_WEIGHTS["core"] > GapConfig.TIER_WEIGHTS["role_specific"]
        assert GapConfig.TIER_WEIGHTS["role_specific"] > GapConfig.TIER_WEIGHTS["bonus"]


class TestGapAnalyzerExtraction:
    """Test structured extraction functionality."""
    
    def test_jd_requirements_extraction(self):
        """Should extract requirements from job description."""
        analyzer = EnhancedGapAnalyzer()
        jd_text = """
        Senior Python Developer Position
        
        Requirements:
        - 5+ years of Python development experience
        - Strong knowledge of Django and Flask
        - Experience with PostgreSQL and Redis
        - Familiarity with AWS services
        - Must have: Kubernetes, Docker
        - Preferred: React, TypeScript
        
        Responsibilities:
        - Build scalable web applications
        - Deploy and manage microservices
        """
        
        req = analyzer._extract_jd_requirements(jd_text)
        
        # Should extract skills
        skill_names = {s.name.lower() for s in req.required_skills + req.preferred_skills}
        assert "python" in skill_names
        assert "django" in skill_names or "flask" in skill_names
        
        # Should extract years
        assert req.years_experience == 5
        
        # Should extract seniority
        assert req.seniority == "senior"
    
    def test_resume_content_extraction(self):
        """Should extract content from resume."""
        analyzer = EnhancedGapAnalyzer()
        resume_text = """
        John Doe - Software Engineer
        
        Skills: Python, JavaScript, React, Node.js, PostgreSQL
        
        Experience:
        Senior Developer at Tech Corp (2020 - Present)
        - Built web applications using React and Node.js
        - Managed PostgreSQL databases
        
        Education:
        BS Computer Science, 2019
        
        Certifications:
        - AWS Certified Solutions Architect
        """
        
        content = analyzer._extract_resume_content(resume_text)
        
        # Should extract skills
        skill_names = {s.name.lower() for s in content.skills}
        assert "python" in skill_names
        assert "react" in skill_names
        
        # Should calculate years of experience
        assert content.experience_years is not None
        assert content.experience_years >= 6  # 2020 to 2026


class TestGapDetection:
    """Test gap detection functionality."""
    
    def test_computes_gaps_correctly(self):
        """Should correctly identify missing skills."""
        analyzer = EnhancedGapAnalyzer()
        
        from app.services.enhanced_gap_analyzer import StructuredRequirements, StructuredResume, ExtractedSkill
        
        jd = StructuredRequirements(
            required_skills=[
                ExtractedSkill(name="python", source="jd", is_required=True),
                ExtractedSkill(name="django", source="jd", is_required=True),
                ExtractedSkill(name="kubernetes", source="jd", is_required=True),
            ],
            preferred_skills=[
                ExtractedSkill(name="react", source="jd", is_required=False),
            ]
        )
        
        resume = StructuredResume(
            skills=[
                ExtractedSkill(name="python", source="resume"),
                ExtractedSkill(name="react", source="resume"),
            ]
        )
        
        gaps = analyzer._compute_gaps(jd, resume)
        
        gap_skills = {g.skill.lower() for g in gaps["skills"]}
        assert "django" in gap_skills  # Missing
        assert "kubernetes" in gap_skills  # Missing
        assert "python" not in gap_skills  # Present
        assert "react" not in gap_skills  # Present
    
    def test_does_not_flag_soft_skills(self):
        """Should not flag generic soft skills as gaps."""
        analyzer = EnhancedGapAnalyzer()
        
        resume_text = "Skills: Python, communication, teamwork"
        jd_text = "Required: Python, communication skills"
        
        result = analyzer.analyze(resume_text, jd_text)
        
        # Should not include "communication" as a gap
        skill_names = {s["skill"].lower() for s in result["skills"]}
        assert "communication" not in skill_names


class TestCountEnforcement:
    """Test that output counts are enforced."""
    
    def test_minimum_skills_enforced(self):
        """Should always return at least MIN_SKILLS."""
        analyzer = EnhancedGapAnalyzer()
        
        # Minimal input
        resume_text = "Skills: Python"
        jd_text = "Required: Python"
        
        result = analyzer.analyze(resume_text, jd_text)
        
        assert len(result["skills"]) >= GapConfig.MIN_SKILLS
        assert len(result["skills"]) <= GapConfig.MAX_SKILLS
    
    def test_minimum_certifications_enforced(self):
        """Should always return at least MIN_CERTIFICATIONS."""
        analyzer = EnhancedGapAnalyzer()
        
        resume_text = "Skills: Python"
        jd_text = "Required: Python"
        
        result = analyzer.analyze(resume_text, jd_text)
        
        assert len(result["certifications"]) >= GapConfig.MIN_CERTIFICATIONS
        assert len(result["certifications"]) <= GapConfig.MAX_CERTIFICATIONS
    
    def test_minimum_projects_enforced(self):
        """Should always return at least MIN_PROJECTS."""
        analyzer = EnhancedGapAnalyzer()
        
        resume_text = "Skills: Python"
        jd_text = "Required: Python"
        
        result = analyzer.analyze(resume_text, jd_text)
        
        assert len(result["projects"]) >= GapConfig.MIN_PROJECTS
        assert len(result["projects"]) <= GapConfig.MAX_PROJECTS
    
    def test_minimum_resources_enforced(self):
        """Should always return at least MIN_RESOURCES."""
        analyzer = EnhancedGapAnalyzer()
        
        resume_text = "Skills: Python"
        jd_text = "Required: Python"
        
        result = analyzer.analyze(resume_text, jd_text)
        
        assert len(result["resources"]) >= GapConfig.MIN_RESOURCES
        assert len(result["resources"]) <= GapConfig.MAX_RESOURCES


class TestRankingAndOrdering:
    """Test that items are properly ranked."""
    
    def test_skills_ranked_by_priority(self):
        """Skills should be ordered by priority."""
        analyzer = EnhancedGapAnalyzer()
        
        # Create gaps with different priorities
        gaps = {
            "skills": [
                GapSkill(skill="Bonus Skill", priority="Low", tier="bonus"),
                GapSkill(skill="Critical Skill", priority="Critical", tier="core"),
                GapSkill(skill="High Skill", priority="High", tier="core"),
            ],
            "certifications": [],
            "projects": [],
            "resources": [],
        }
        
        ranked = analyzer._rank_and_order(gaps)
        
        skills = ranked["skills"]
        assert skills[0].skill == "Critical Skill"
        assert skills[1].skill == "High Skill"
        assert skills[2].skill == "Bonus Skill"


class TestCredibilityValidation:
    """Test credibility validation."""
    
    def test_non_credible_urls_stripped(self):
        """Non-credible URLs should be removed."""
        analyzer = EnhancedGapAnalyzer()
        
        gaps = {
            "skills": [],
            "certifications": [
                GapCertification(name="Good Cert", url="https://aws.amazon.com/certification/"),
                GapCertification(name="Bad Cert", url="https://fake-cert-mill.xyz/buy"),
            ],
            "projects": [],
            "resources": [],
        }
        
        validated = analyzer._validate_credibility(gaps)
        
        assert validated["certifications"][0].url  # Good URL kept
        assert validated["certifications"][1].url == ""  # Bad URL stripped


# ═══════════════════════════════════════════════════════════════════════════════
# END-TO-END TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestEndToEndGapAnalysis:
    """End-to-end tests of the complete gap analysis pipeline."""
    
    def test_full_analysis_pipeline(self):
        """Complete analysis should return valid structured output."""
        resume_text = """
        Jane Smith - Data Scientist
        
        Skills: Python, pandas, scikit-learn, SQL
        Experience: 3 years in data analysis and machine learning
        
        Projects:
        - Built customer segmentation model using K-means
        - Created dashboards with Tableau
        """
        
        jd_text = """
        Senior ML Engineer Position
        
        Required Skills:
        - Python, PyTorch, TensorFlow
        - Deep Learning, NLP, Computer Vision
        - MLOps, Docker, Kubernetes
        - 5+ years experience
        
        Preferred:
        - LLMs, RAG systems
        - AWS or GCP certification
        """
        
        result = analyze_gaps(resume_text, jd_text)
        
        # Verify structure
        assert "skills" in result
        assert "certifications" in result
        assert "projects" in result
        assert "resources" in result
        assert "extraction_metadata" in result
        
        # Verify counts
        assert len(result["skills"]) >= GapConfig.MIN_SKILLS
        assert len(result["certifications"]) >= GapConfig.MIN_CERTIFICATIONS
        assert len(result["projects"]) >= GapConfig.MIN_PROJECTS
        assert len(result["resources"]) >= GapConfig.MIN_RESOURCES
        
        # Verify skill structure
        for skill in result["skills"]:
            assert "skill" in skill
            assert "tier" in skill
            assert "priority" in skill
        
        # Verify certification structure
        for cert in result["certifications"]:
            assert "name" in cert
            assert "provider" in cert
        
        # Verify project structure
        for project in result["projects"]:
            assert "name" in project
            assert "description" in project
        
        # Verify resource structure
        for resource in result["resources"]:
            assert "name" in resource
            assert "resource_type" in resource
    
    def test_analysis_with_llm_merge(self):
        """Should correctly merge with LLM-provided gaps."""
        resume_text = "Skills: Python"
        jd_text = "Required: Python, React"
        
        llm_gaps = {
            "skills": [
                {"skill": "React", "tier": "core", "priority": "High", "why": "Required for frontend"},
                {"skill": "TypeScript", "tier": "core", "priority": "Medium"},
            ],
            "certifications": [
                {"name": "AWS Developer", "provider": "AWS"},
            ],
            "projects": [
                {"name": "Build React App", "description": "Full-stack React application"},
            ],
            "resources": [
                {"name": "React Docs", "url": "https://react.dev", "resource_type": "official_docs"},
            ],
        }
        
        result = analyze_gaps(resume_text, jd_text, llm_gaps)
        
        # Should include LLM skills
        skill_names = {s["skill"] for s in result["skills"]}
        assert "React" in skill_names
        assert "TypeScript" in skill_names
        
        # Should include LLM certs
        cert_names = {c["name"] for c in result["certifications"]}
        assert "AWS Developer" in cert_names
    
    def test_analysis_includes_catalog_data(self):
        """Analysis should include data from catalog."""
        resume_text = "Skills: Python"
        jd_text = "Required: Python, Docker, Kubernetes"
        
        result = analyze_gaps(resume_text, jd_text)
        
        # Should include catalog certifications for Docker/Kubernetes
        cert_providers = {c["provider"] for c in result["certifications"]}
        assert any(p in cert_providers for p in ["Docker", "CNCF", "AWS"])


class TestGapAnalysisStats:
    """Test statistics functions."""
    
    def test_catalog_stats(self):
        """Should return accurate catalog statistics."""
        stats = get_catalog_stats()
        
        assert "total_skills" in stats
        assert "total_certifications" in stats
        assert "total_projects" in stats
        assert "total_resources" in stats
        assert "domains" in stats
        assert "skill_tiers" in stats
        
        assert stats["total_skills"] >= 40
        assert stats["total_certifications"] >= 20
    
    def test_gap_analysis_stats(self):
        """Should return gap analysis configuration."""
        stats = get_gap_analysis_stats()
        
        assert "catalog" in stats
        assert "config" in stats
        
        config = stats["config"]
        assert "min_skills" in config
        assert "max_skills" in config


# ═══════════════════════════════════════════════════════════════════════════════
# REGRESSION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestBackwardCompatibility:
    """Ensure backward compatibility with existing code."""
    
    def test_old_gap_catalog_still_works(self):
        """Original gap_catalog module should still function."""
        from app.services.gap_catalog import lookup_skill as old_lookup
        
        entry = old_lookup("Python")
        assert entry is not None
        assert entry.skill == "Python"
    
    def test_enhanced_lookup_matches_old(self):
        """Enhanced lookup should be compatible with old."""
        from app.services.gap_catalog import lookup_skill as old_lookup
        from app.services.enhanced_gap_catalog import lookup_skill as new_lookup
        
        test_skills = ["Python", "Docker", "Kubernetes", "AWS"]
        
        for skill in test_skills:
            old_entry = old_lookup(skill)
            new_entry = new_lookup(skill)
            
            if old_entry:
                assert new_entry is not None
                assert old_entry.skill == new_entry.skill


# ═══════════════════════════════════════════════════════════════════════════════
# PERFORMANCE TESTS (Optional - can be run separately)
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.mark.slow
class TestPerformance:
    """Performance tests for gap analysis."""
    
    def test_analysis_completes_quickly(self):
        """Gap analysis should complete in reasonable time."""
        import time
        
        analyzer = EnhancedGapAnalyzer()
        
        resume_text = "Skills: " + ", ".join([f"Skill{i}" for i in range(20)])
        jd_text = "Required: " + ", ".join([f"Skill{i}" for i in range(30)])
        
        start = time.time()
        result = analyzer.analyze(resume_text, jd_text)
        elapsed = time.time() - start
        
        # Should complete in under 5 seconds (pure Python processing)
        assert elapsed < 5.0, f"Analysis took {elapsed:.2f}s, expected < 5s"
    
    def test_catalog_lookup_performance(self):
        """Catalog lookups should be fast."""
        import time
        
        skills = list(SKILLS_CATALOG.keys())[:50]
        
        start = time.time()
        for _ in range(100):
            for skill in skills:
                lookup_skill(skill)
        elapsed = time.time() - start
        
        # 5000 lookups should take less than 1 second
        assert elapsed < 1.0, f"Lookups took {elapsed:.2f}s, expected < 1s"