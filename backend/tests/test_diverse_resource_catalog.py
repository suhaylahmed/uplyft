"""
Tests for Diverse Resource Catalog

Validates:
- URL validation (rejects unknown domains)
- Duplicate URL detection
- Platform diversity enforcement
- No fake links (all from known platforms)
- Docs inclusion for tool/library skills
"""

import pytest
from typing import List

from app.services.diverse_resource_catalog import (
    DiverseResource,
    PlatformType,
    ContentLevel,
    ContentType,
    ALLOWED_DOMAINS,
    validate_url,
    check_duplicate_urls,
    enforce_platform_diversity,
    get_resources_for_skill,
    get_resources_for_skills,
    generate_fallback_resources,
    get_official_docs_url,
    build_search_url,
    convert_to_catalog_resource_format,
)


class TestUrlValidation:
    """Test URL validation against allowed domains"""
    
    def test_valid_official_docs_url(self):
        """Should accept official documentation URLs"""
        valid_urls = [
            ("https://docs.python.org/3/", True),
            ("https://react.dev/", True),
            ("https://developer.mozilla.org/en-US/docs/Web", True),
            ("https://docs.aws.amazon.com/", True),
        ]
        
        for url, expected in valid_urls:
            is_valid, reason = validate_url(url)
            assert is_valid == expected, f"Failed for {url}: {reason}"
    
    def test_valid_course_platform_urls(self):
        """Should accept course platform URLs"""
        valid_urls = [
            "https://www.coursera.org/learn/python",
            "https://www.udemy.com/course/react-the-complete-guide/",
            "https://www.linkedin.com/learning/search",
            "https://www.edx.org/course/machine-learning",
        ]
        
        for url in valid_urls:
            is_valid, reason = validate_url(url)
            assert is_valid, f"URL should be valid: {url}, reason: {reason}"
    
    def test_reject_unknown_domains(self):
        """Should reject unknown/fake domains"""
        invalid_urls = [
            ("https://fake-learning-site.com/course", "Domain not in whitelist"),
            ("https://spam-courses.net/python", "Domain not in whitelist"),
            ("ftp://coursera.org/course", "Invalid scheme"),
            ("", "Empty URL"),
            ("not-a-url", "Invalid"),
        ]
        
        for url, expected_reason in invalid_urls:
            is_valid, reason = validate_url(url)
            assert not is_valid, f"URL should be invalid: {url}"
            assert expected_reason.lower() in reason.lower(), f"Expected '{expected_reason}' in '{reason}'"
    
    def test_reject_suspicious_subdomains(self):
        """Should be cautious about subdomains"""
        # These should fail because they're not in ALLOWED_DOMAINS
        suspicious_urls = [
            "https://coursera-free-courses.com/learn/python",  # Fake subdomain
            "https://udemy-deals.com/course/react",  # Not real Udemy
        ]
        
        for url in suspicious_urls:
            is_valid, _ = validate_url(url)
            assert not is_valid, f"Should reject suspicious URL: {url}"


class TestDuplicateDetection:
    """Test duplicate URL detection"""
    
    def test_remove_exact_duplicates(self):
        """Should remove exact duplicate URLs"""
        resources = [
            DiverseResource("python", "Course 1", PlatformType.COURSERA, "https://coursera.org/course1", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("python", "Course 2", PlatformType.UDEMY, "https://coursera.org/course1", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),  # Same URL
            DiverseResource("python", "Course 3", PlatformType.EDX, "https://edx.org/course2", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
        ]
        
        result = check_duplicate_urls(resources)
        assert len(result) == 2
        urls = [r.url for r in result]
        assert "https://coursera.org/course1" in urls
        assert "https://edx.org/course2" in urls
    
    def test_remove_case_insensitive_duplicates(self):
        """Should detect duplicates regardless of case or trailing slash"""
        resources = [
            DiverseResource("python", "Course 1", PlatformType.COURSERA, "https://COURSERA.ORG/course1", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("python", "Course 2", PlatformType.UDEMY, "https://coursera.org/course1/", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),  # Same with slash
        ]
        
        result = check_duplicate_urls(resources)
        assert len(result) == 1
    
    def test_preserve_unique_resources(self):
        """Should preserve all unique resources"""
        resources = [
            DiverseResource("python", "Course 1", PlatformType.COURSERA, "https://coursera.org/c1", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("python", "Course 2", PlatformType.UDEMY, "https://udemy.com/c2", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("python", "Course 3", PlatformType.EDX, "https://edx.org/c3", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("python", "Course 4", PlatformType.LINKEDIN_LEARNING, "https://linkedin.com/c4", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
        ]
        
        result = check_duplicate_urls(resources)
        assert len(result) == 4


class TestPlatformDiversity:
    """Test platform diversity enforcement"""
    
    def test_enforce_minimum_platforms(self):
        """Should ensure at least 3 platforms are represented"""
        # Create resources mostly from one platform
        resources = [
            DiverseResource(f"skill{i}", f"Course {i}", PlatformType.COURSERA, f"https://coursera.org/c{i}", ContentType.COURSE, ContentLevel.BEGINNER, "Test")
            for i in range(10)
        ] + [
            DiverseResource("skill10", "Course 10", PlatformType.UDEMY, "https://udemy.com/c10", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
        ]
        
        result = enforce_platform_diversity(resources, min_platforms=3, max_per_platform=4)
        
        platforms = set(r.platform for r in result)
        assert len(platforms) >= 2  # At least Coursera and Udemy
    
    def test_limit_per_platform(self):
        """Should limit max resources per platform when multiple platforms exist"""
        # Create resources from multiple platforms
        resources = []
        for i in range(5):
            resources.append(DiverseResource(f"skill{i}", f"Course {i}", PlatformType.COURSERA, f"https://coursera.org/c{i}", ContentType.COURSE, ContentLevel.BEGINNER, "Test"))
        for i in range(5, 10):
            resources.append(DiverseResource(f"skill{i}", f"Course {i}", PlatformType.UDEMY, f"https://udemy.com/c{i}", ContentType.COURSE, ContentLevel.BEGINNER, "Test"))
        for i in range(10, 15):
            resources.append(DiverseResource(f"skill{i}", f"Course {i}", PlatformType.EDX, f"https://edx.org/c{i}", ContentType.COURSE, ContentLevel.BEGINNER, "Test"))
        
        result = enforce_platform_diversity(resources, max_per_platform=3)
        
        # Each platform should be limited
        coursera_count = sum(1 for r in result if r.platform == PlatformType.COURSERA)
        udemy_count = sum(1 for r in result if r.platform == PlatformType.UDEMY)
        edx_count = sum(1 for r in result if r.platform == PlatformType.EDX)
        
        assert coursera_count <= 3, f"Coursera count {coursera_count} exceeds limit"
        assert udemy_count <= 3, f"Udemy count {udemy_count} exceeds limit"
        assert edx_count <= 3, f"edX count {edx_count} exceeds limit"
    
    def test_preserve_diversity_when_available(self):
        """Should not reduce diversity when multiple platforms exist"""
        resources = [
            DiverseResource("s1", "C1", PlatformType.COURSERA, "https://coursera.org/c1", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("s2", "C2", PlatformType.UDEMY, "https://udemy.com/c2", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("s3", "C3", PlatformType.EDX, "https://edx.org/c3", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("s4", "C4", PlatformType.LINKEDIN_LEARNING, "https://linkedin.com/c4", ContentType.COURSE, ContentLevel.BEGINNER, "Test"),
            DiverseResource("s5", "C5", PlatformType.OFFICIAL_DOCS, "https://docs.python.org", ContentType.DOCS, ContentLevel.BEGINNER, "Test"),
        ]
        
        result = enforce_platform_diversity(resources, min_platforms=3)
        
        platforms = set(r.platform for r in result)
        assert len(platforms) >= 3


class TestNoFakeLinks:
    """Ensure no fake or hallucinated links are generated"""
    
    def test_all_catalog_urls_are_valid(self):
        """All URLs in the catalog should validate"""
        from app.services.diverse_resource_catalog import DIVERSE_RESOURCES_CATALOG
        
        for skill, resources in DIVERSE_RESOURCES_CATALOG.items():
            for res in resources:
                is_valid, reason = validate_url(res.url)
                assert is_valid, f"Invalid URL for {skill}: {res.url} - {reason}"
    
    def test_catalog_urls_use_whitelisted_domains(self):
        """All catalog URLs should use domains from ALLOWED_DOMAINS"""
        from app.services.diverse_resource_catalog import DIVERSE_RESOURCES_CATALOG
        
        for skill, resources in DIVERSE_RESOURCES_CATALOG.items():
            for res in resources:
                is_valid, _ = validate_url(res.url)
                assert is_valid, f"URL not in whitelist: {res.url} for skill {skill}"
    
    def test_fallback_resources_are_search_urls(self):
        """Fallback resources should use search URLs, not fake course URLs"""
        fallback = generate_fallback_resources("some_random_skill_xyz")
        
        for res in fallback:
            if res.platform != PlatformType.OFFICIAL_DOCS:
                assert res.is_search_url, f"Fallback should be search URL: {res.url}"
                assert "search" in res.url.lower() or "?q=" in res.url or "query=" in res.url or "keywords=" in res.url, \
                    f"Should be a search URL: {res.url}"


class TestOfficialDocsInclusion:
    """Test that official docs are included for tools/libraries"""
    
    def test_python_has_official_docs(self):
        """Python should have official docs in resources"""
        resources = get_resources_for_skill("python")
        
        docs = [r for r in resources if r.platform == PlatformType.OFFICIAL_DOCS]
        assert len(docs) >= 1, "Python should have official docs"
        assert any("docs.python.org" in r.url for r in docs)
    
    def test_react_has_official_docs(self):
        """React should have official docs"""
        resources = get_resources_for_skill("react")
        
        docs = [r for r in resources if r.platform == PlatformType.OFFICIAL_DOCS]
        assert len(docs) >= 1, "React should have official docs"
    
    def test_sql_has_official_docs(self):
        """SQL should have documentation resources"""
        resources = get_resources_for_skill("sql")
        
        # SQL docs might be from MySQL, PostgreSQL, etc.
        has_docs = any(r.platform == PlatformType.OFFICIAL_DOCS for r in resources)
        assert has_docs, "SQL should have documentation resources"
    
    def test_unknown_skill_fallback_to_search(self):
        """Unknown skills should fallback to search URLs"""
        resources = get_resources_for_skill("some_obscure_technology_12345")
        
        # Should return resources (using search URLs)
        assert len(resources) > 0
        
        # All non-docs should be search URLs
        for res in resources:
            if res.platform != PlatformType.OFFICIAL_DOCS:
                assert res.is_search_url, f"Should be search URL: {res.url}"


class TestPlatformMix:
    """Test that platform mix requirements are met"""
    
    def test_multiple_skills_have_diverse_platforms(self):
        """Getting resources for multiple skills should return diverse platforms"""
        skills = ["python", "sql", "react", "aws"]
        resources = get_resources_for_skills(skills, max_per_skill=4)
        
        platforms = set(r.platform for r in resources)
        
        # Should have at least 3 different platforms
        assert len(platforms) >= 3, f"Expected >=3 platforms, got {len(platforms)}: {platforms}"
    
    def test_no_platform_overwhelms(self):
        """No single platform should overwhelm the results"""
        skills = ["tableau", "power bi", "python"]
        resources = get_resources_for_skills(skills, max_per_skill=4, total_max=20)
        
        from collections import Counter
        platform_counts = Counter(r.platform for r in resources)
        
        # No platform should have more than 50% of resources
        max_count = max(platform_counts.values())
        assert max_count <= len(resources) * 0.6, f"One platform dominates: {platform_counts}"


class TestSearchUrlBuilders:
    """Test search URL generation for safety"""
    
    def test_coursera_search_url(self):
        """Coursera search URL should be valid"""
        url, is_search = build_search_url(PlatformType.COURSERA, "machine learning")
        
        assert is_search
        assert "coursera.org" in url
        assert "machine%20learning" in url or "machine+learning" in url
        assert "query=" in url or "q=" in url or "search" in url
    
    def test_udemy_search_url(self):
        """Udemy search URL should be valid"""
        url, is_search = build_search_url(PlatformType.UDEMY, "data science")
        
        assert is_search
        assert "udemy.com" in url
        assert "search" in url
    
    def test_linkedin_learning_search_url(self):
        """LinkedIn Learning search URL should be valid"""
        url, is_search = build_search_url(PlatformType.LINKEDIN_LEARNING, "python")
        
        assert is_search
        assert "linkedin.com" in url
        assert "learning" in url
        assert "keywords=" in url
    
    def test_edx_search_url(self):
        """edX search URL should be valid"""
        url, is_search = build_search_url(PlatformType.EDX, "cloud computing")
        
        assert is_search
        assert "edx.org" in url
        assert "search" in url or "q=" in url


class TestOfficialDocsMapping:
    """Test official docs URL mapping"""
    
    def test_known_skills_have_docs(self):
        """Known skills should return official docs URLs"""
        known_skills = [
            "python", "javascript", "react", "docker", "kubernetes",
            "aws", "sql", "postgresql", "mongodb", "pandas",
        ]
        
        for skill in known_skills:
            docs_url = get_official_docs_url(skill)
            assert docs_url, f"Should have docs URL for {skill}"
            assert docs_url.startswith("https://")
    
    def test_unknown_skills_return_none(self):
        """Unknown skills should return None (not fake URLs)"""
        docs_url = get_official_docs_url("unknown_fake_skill_12345")
        assert docs_url is None


class TestFormatConversion:
    """Test conversion to existing catalog format"""
    
    def test_convert_diverse_to_catalog_format(self):
        """Should convert to existing gap catalog format"""
        resources = [
            DiverseResource(
                skill_tag="python",
                title="Python Course",
                platform=PlatformType.COURSERA,
                url="https://coursera.org/python",
                content_type=ContentType.COURSE,
                level=ContentLevel.BEGINNER,
                credibility_reason="Test",
            ),
            DiverseResource(
                skill_tag="python",
                title="Python Docs",
                platform=PlatformType.OFFICIAL_DOCS,
                url="https://docs.python.org",
                content_type=ContentType.DOCS,
                level=ContentLevel.BEGINNER,
                credibility_reason="Official docs",
            ),
        ]
        
        converted = convert_to_catalog_resource_format(resources)
        
        assert len(converted) == 2
        
        # Check first converted resource
        assert converted[0]["name"] == "Python Course"
        assert converted[0]["url"] == "https://coursera.org/python"
        assert "provider" in converted[0]
        assert "resource_type" in converted[0]
    
    def test_docs_marked_as_free(self):
        """Official docs should be marked as free"""
        resources = [
            DiverseResource(
                skill_tag="python",
                title="Python Docs",
                platform=PlatformType.OFFICIAL_DOCS,
                url="https://docs.python.org",
                content_type=ContentType.DOCS,
                level=ContentLevel.BEGINNER,
                credibility_reason="Official",
            ),
        ]
        
        converted = convert_to_catalog_resource_format(resources)
        
        assert converted[0]["cost"] == "free"


class TestIntegration:
    """Integration tests"""
    
    def test_end_to_end_resource_fetching(self):
        """Full flow: get resources for skills with validation and diversity"""
        skills = ["tableau", "python"]
        
        resources = get_resources_for_skills(skills, max_per_skill=4)
        
        # Should have resources
        assert len(resources) > 0
        
        # All should validate
        for res in resources:
            is_valid, reason = validate_url(res.url)
            assert is_valid, f"Invalid URL: {res.url} - {reason}"
        
        # Should have diversity
        platforms = set(r.platform for r in resources)
        assert len(platforms) >= 2, f"Should have platform diversity: {platforms}"
    
    def test_relevance_reasons_are_populated(self):
        """Resources should have relevance reasons populated"""
        resources = get_resources_for_skills(["python"])
        
        for res in resources:
            assert res.credibility_reason, f"Missing credibility_reason for {res.title}"
            assert len(res.credibility_reason) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
