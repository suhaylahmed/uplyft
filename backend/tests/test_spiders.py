"""
Tests for Scrapy spiders using HTML fixtures.

These tests verify spider parsing logic without hitting live websites.
"""

import json
import pytest
from pathlib import Path

from scrapy.http import HtmlResponse, Request

# Import spiders
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraping.resumex_scraper.spiders.aws_certifications import AWSCertificationsSpider
from scraping.resumex_scraper.spiders.mdn_docs import MDNDocsSpider
from scraping.resumex_scraper.spiders.github_projects import GitHubProjectsSpider


# Fixture paths
FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestAWSCertificationsSpider:
    """Tests for AWS Certifications Spider"""
    
    @pytest.fixture
    def spider(self):
        return AWSCertificationsSpider()
    
    @pytest.fixture
    def aws_response(self):
        """Load AWS certification page fixture"""
        html_path = FIXTURES_DIR / "aws_certification_page.html"
        html_content = html_path.read_text()
        
        request = Request(url="https://aws.amazon.com/certification/")
        return HtmlResponse(
            url="https://aws.amazon.com/certification/",
            body=html_content.encode('utf-8'),
            request=request,
        )
    
    def test_extract_structured_data(self, spider, aws_response):
        """Test JSON-LD structured data extraction"""
        data = spider._extract_structured_data(aws_response)
        
        assert len(data) >= 1
        assert any(item['title'] == "AWS Certified Solutions Architect - Associate" for item in data)
    
    def test_extract_from_json_ld(self, spider):
        """Test JSON-LD item extraction"""
        json_ld = {
            "@context": "https://schema.org",
            "@type": "Course",
            "name": "AWS Certified Developer - Associate",
            "provider": {"name": "Amazon Web Services"},
            "url": "https://aws.amazon.com/certification/certified-developer-associate/",
            "description": "Test description",
            "educationalLevel": "intermediate"
        }
        
        item = spider._extract_from_json_ld(json_ld, "https://aws.amazon.com/test")
        
        assert item is not None
        assert item["title"] == "AWS Certified Developer - Associate"
        assert item["provider"] == "Amazon Web Services"
        assert item["item_type"] == "certification"
        assert item["level"] == "intermediate"
    
    def test_create_certification_item(self, spider):
        """Test creating certification from known data"""
        cert_data = {
            "title": "AWS Certified Cloud Practitioner",
            "level": "beginner",
            "cost": "$100 USD",
            "duration": "90 minutes",
        }
        
        item = spider._create_certification_item("cloud-practitioner", cert_data)
        
        assert item["title"] == "AWS Certified Cloud Practitioner"
        assert item["level"] == "beginner"
        assert item["cost"] == "$100 USD"
        assert item["provider"] == "Amazon Web Services (AWS)"
        assert item["source_domain"] == "aws.amazon.com"
        assert "cloud" in item["tags"]
    
    def test_determine_level(self, spider):
        """Test level determination"""
        assert spider._determine_level("/certified-cloud-practitioner/", "") == "beginner"
        assert spider._determine_level("/associate/", "Associate Exam") == "intermediate"
        assert spider._determine_level("/professional/", "Professional") == "advanced"
        assert spider._determine_level("/test/", "Unknown") == "intermediate"  # Default
    
    def test_extract_cost(self, spider):
        """Test cost extraction from text"""
        assert spider._extract_cost("The exam costs $150 USD") == "$150 USD"
        assert spider._extract_cost("Price: $300") == "$300"
        assert spider._extract_cost("No price here") == "Paid"  # Default
    
    def test_extract_tags(self, spider):
        """Test tag extraction"""
        tags = spider._extract_tags("AWS Solutions Architect Certification", "")
        assert "aws" in tags
        assert "cloud" in tags
        assert "certification" in tags
        assert "architecture" in tags
        
        # Developer cert
        tags = spider._extract_tags("AWS Certified Developer", "")
        assert "development" in tags
        assert "coding" in tags


class TestMDNDocsSpider:
    """Tests for MDN Docs Spider"""
    
    @pytest.fixture
    def spider(self):
        return MDNDocsSpider()
    
    @pytest.fixture
    def mdn_response(self):
        """Load MDN docs page fixture"""
        html_path = FIXTURES_DIR / "mdn_docs_page.html"
        html_content = html_path.read_text()
        
        request = Request(url="https://developer.mozilla.org/en-US/docs/Learn/JavaScript")
        return HtmlResponse(
            url="https://developer.mozilla.org/en-US/docs/Learn/JavaScript",
            body=html_content.encode('utf-8'),
            request=request,
        )
    
    def test_extract_title(self, spider, mdn_response):
        """Test title extraction"""
        title = spider._extract_title(mdn_response)
        assert title == "Learn JavaScript"
    
    def test_extract_summary(self, spider, mdn_response):
        """Test summary extraction"""
        summary = spider._extract_summary(mdn_response)
        assert "JavaScript" in summary
    
    def test_determine_level(self, spider):
        """Test level determination"""
        assert spider._determine_level("/en-US/docs/Learn/", "Getting Started") == "beginner"
        assert spider._determine_level("/en-US/docs/Web/API/", "Web API") == "intermediate"
        assert spider._determine_level("/en-US/docs/Web/Performance/", "Performance") == "advanced"
    
    def test_extract_tags(self, spider):
        """Test tag extraction"""
        tags = spider._extract_tags(
            "https://developer.mozilla.org/en-US/docs/Learn/JavaScript",
            "Learn JavaScript"
        )
        assert "mdn" in tags
        assert "javascript" in tags
        assert "js" in tags
        assert "programming" in tags
    
    def test_should_follow(self, spider):
        """Test URL filtering"""
        assert spider._should_follow("/en-US/docs/Web/API") == True
        assert spider._should_follow("/en-US/docs/Learn/JavaScript") == True
        assert spider._should_follow("/fr/docs/Web") == False  # Wrong language
        assert spider._should_follow("/en-US/docs/Games") == False  # Skipped category
    
    def test_extract_from_json_ld(self, spider):
        """Test JSON-LD extraction for resources"""
        json_ld = {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": "CSS Grid Layout",
            "url": "https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_Grid_Layout",
            "description": "CSS Grid Layout excels at dividing a page into major regions"
        }
        
        item = spider._extract_from_json_ld(json_ld, "https://developer.mozilla.org/test")
        
        assert item is not None
        assert item["title"] == "CSS Grid Layout"
        assert item["item_type"] == "resource"
        assert item["provider"] == "MDN Web Docs (Mozilla)"
        assert item["cost"] == "free"


class TestGitHubProjectsSpider:
    """Tests for GitHub Projects Spider"""
    
    @pytest.fixture
    def spider(self):
        return GitHubProjectsSpider()
    
    @pytest.fixture
    def github_response(self):
        """Load GitHub topic page fixture"""
        html_path = FIXTURES_DIR / "github_topic_page.html"
        html_content = html_path.read_text()
        
        request = Request(url="https://github.com/topics/react")
        return HtmlResponse(
            url="https://github.com/topics/react",
            body=html_content.encode('utf-8'),
            request=request,
        )
    
    def test_extract_topic(self, spider):
        """Test topic extraction from URL"""
        assert spider._extract_topic("https://github.com/topics/react") == "react"
        assert spider._extract_topic("https://github.com/topics/python") == "python"
        assert spider._extract_topic("https://github.com/topics/machine-learning") == "machine-learning"
    
    def test_parse_count(self, spider):
        """Test parsing star/fork counts"""
        assert spider._parse_count("220k") == 220000
        assert spider._parse_count("1.5k") == 1500
        assert spider._parse_count("50") == 50
        assert spider._parse_count("2.3m") == 2300000
        assert spider._parse_count("invalid") == 0
    
    def test_get_topic_tags(self, spider):
        """Test getting tags for topics"""
        react_tags = spider._get_topic_tags("react")
        assert "react" in react_tags
        assert "frontend" in react_tags
        assert "javascript" in react_tags
        
        python_tags = spider._get_topic_tags("python")
        assert "python" in python_tags
        assert "programming" in python_tags
    
    def test_determine_level(self, spider):
        """Test project level determination"""
        assert spider._determine_level(50000, 5000) == "advanced"
        assert spider._determine_level(5000, 500) == "intermediate"
        assert spider._determine_level(100, 10) == "beginner"
    
    def test_estimate_duration(self, spider):
        """Test duration estimation"""
        assert spider._estimate_duration("beginner") == "1-2 weeks"
        assert spider._estimate_duration("intermediate") == "2-4 weeks"
        assert spider._estimate_duration("advanced") == "1-2 months"


class TestSpiderIntegration:
    """Integration tests for spider functionality"""
    
    def test_spider_items_have_required_fields(self):
        """Verify all spiders produce items with required fields"""
        from scraping.resumex_scraper.items import CertificationItem, ResourceItem, ProjectItem
        
        # Certification
        cert = CertificationItem()
        cert["title"] = "Test Cert"
        cert["provider"] = "Test Provider"
        cert["url"] = "https://example.com/cert"
        cert["source_domain"] = "example.com"
        
        assert cert["item_type"] == "certification"
        assert cert["title"] == "Test Cert"
        
        # Resource
        resource = ResourceItem()
        resource["title"] = "Test Resource"
        resource["provider"] = "Test Provider"
        resource["url"] = "https://example.com/resource"
        resource["source_domain"] = "example.com"
        
        assert resource["item_type"] == "resource"
        
        # Project
        project = ProjectItem()
        project["title"] = "Test Project"
        project["provider"] = "GitHub"
        project["url"] = "https://github.com/test/project"
        project["source_domain"] = "github.com"
        
        assert project["item_type"] == "project"
    
    def test_item_to_db_dict(self):
        """Test conversion to DB-ready dictionary"""
        from scraping.resumex_scraper.items import CertificationItem
        
        item = CertificationItem()
        item["title"] = "AWS Certification"
        item["provider"] = "AWS"
        item["url"] = "https://aws.amazon.com/cert"
        item["source_domain"] = "aws.amazon.com"
        item["tags"] = ["cloud", "aws"]
        item["level"] = "intermediate"
        
        db_dict = item.to_db_dict()
        
        assert db_dict["title"] == "AWS Certification"
        assert db_dict["item_type"] == "certification"
        assert db_dict["tags"] == ["cloud", "aws"]
        assert "provider" in db_dict
        assert "url" in db_dict


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
