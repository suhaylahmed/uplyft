"""
Spider for scraping AWS certification information.

This spider extracts AWS certification details from the official AWS certification pages.
It respects robots.txt and uses conservative throttling.

Sources:
- https://aws.amazon.com/certification/
- https://aws.amazon.com/certification/exams/
"""

import json
import logging
from urllib.parse import urljoin, urlparse

import scrapy
from scrapy.http import Response

from resumex_scraper.items import CertificationItem

logger = logging.getLogger(__name__)


class AWSCertificationsSpider(scrapy.Spider):
    """
    Spider for AWS certifications.
    
    Extracts certification details including:
    - Certification name and level
    - Description and prerequisites
    - Exam cost and duration
    - Official URL
    """
    
    name = "aws_certifications"
    allowed_domains = ["aws.amazon.com"]
    
    start_urls = [
        "https://aws.amazon.com/certification/",
    ]
    
    custom_settings = {
        "DOWNLOAD_DELAY": 3,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_START_DELAY": 3,
        "AUTOTHROTTLE_MAX_DELAY": 30,
    }
    
    # Known AWS certifications for fallback/validation
    KNOWN_CERTIFICATIONS = {
        "cloud-practitioner": {
            "title": "AWS Certified Cloud Practitioner",
            "level": "beginner",
            "cost": "$100 USD",
            "duration": "90 minutes",
        },
        "solutions-architect-associate": {
            "title": "AWS Certified Solutions Architect - Associate",
            "level": "intermediate",
            "cost": "$150 USD",
            "duration": "130 minutes",
        },
        "solutions-architect-professional": {
            "title": "AWS Certified Solutions Architect - Professional",
            "level": "advanced",
            "cost": "$300 USD",
            "duration": "180 minutes",
        },
        "developer-associate": {
            "title": "AWS Certified Developer - Associate",
            "level": "intermediate",
            "cost": "$150 USD",
            "duration": "130 minutes",
        },
        "sysops-administrator-associate": {
            "title": "AWS Certified SysOps Administrator - Associate",
            "level": "intermediate",
            "cost": "$150 USD",
            "duration": "180 minutes",
        },
        "devops-engineer-professional": {
            "title": "AWS Certified DevOps Engineer - Professional",
            "level": "advanced",
            "cost": "$300 USD",
            "duration": "180 minutes",
        },
        "data-engineer-associate": {
            "title": "AWS Certified Data Engineer - Associate",
            "level": "intermediate",
            "cost": "$150 USD",
            "duration": "130 minutes",
        },
        "machine-learning-engineer-associate": {
            "title": "AWS Certified Machine Learning Engineer - Associate",
            "level": "intermediate",
            "cost": "$150 USD",
            "duration": "120 minutes",
        },
    }
    
    def parse(self, response: Response):
        """Parse the main certification page"""
        logger.info(f"Parsing AWS certification page: {response.url}")
        
        # Try to extract structured data (JSON-LD)
        structured_data = self._extract_structured_data(response)
        if structured_data:
            for item in structured_data:
                yield item
        
        # Fallback: extract from known certifications list
        for cert_slug, cert_data in self.KNOWN_CERTIFICATIONS.items():
            item = self._create_certification_item(cert_slug, cert_data)
            if item:
                yield item
        
        # Also try to discover new certifications from the page
        for link in response.css('a[href*="/certification/"]'):
            href = link.css("::attr(href)").get()
            if href and any(x in href for x in ["associate", "professional", "practitioner"]):
                url = urljoin(response.url, href)
                yield scrapy.Request(
                    url=url,
                    callback=self.parse_certification_detail,
                    meta={"dont_redirect": True, "handle_httpstatus_list": [301, 302]},
                )
    
    def parse_certification_detail(self, response: Response):
        """Parse individual certification detail page"""
        logger.info(f"Parsing certification detail: {response.url}")
        
        # Extract from JSON-LD
        json_ld = response.css('script[type="application/ld+json"]::text').getall()
        for script in json_ld:
            try:
                data = json.loads(script)
                if isinstance(data, dict) and data.get("@type") in ["Course", "EducationalOccupationalCredential"]:
                    item = self._extract_from_json_ld(data, response.url)
                    if item:
                        yield item
            except json.JSONDecodeError:
                continue
        
        # Extract from HTML structure
        title = response.css("h1::text").get() or response.css("title::text").get()
        if title and "AWS Certified" in title:
            item = CertificationItem()
            item["title"] = title.strip()
            item["url"] = response.url
            item["provider"] = "Amazon Web Services (AWS)"
            item["source_domain"] = "aws.amazon.com"
            
            # Extract summary
            summary = response.css('meta[name="description"]::attr(content)').get()
            if not summary:
                summary = response.css("p.intro::text, .cert-description::text").get()
            item["summary"] = summary.strip() if summary else ""
            
            # Determine level from title or URL
            item["level"] = self._determine_level(response.url, title)
            
            # Extract cost
            cost_text = response.css("*:contains('$')::text").get()
            if cost_text:
                item["cost"] = self._extract_cost(cost_text)
            
            # Extract duration
            duration_text = response.css("*:contains('minutes')::text, *:contains('hours')::text").get()
            if duration_text:
                item["duration"] = self._extract_duration(duration_text)
            
            # Tags
            item["tags"] = self._extract_tags(title, response.url)
            
            yield item
    
    def _extract_structured_data(self, response: Response) -> list:
        """Extract certifications from JSON-LD structured data"""
        items = []
        
        json_ld_scripts = response.css('script[type="application/ld+json"]::text').getall()
        for script in json_ld_scripts:
            try:
                data = json.loads(script)
                
                # Handle array of items
                if isinstance(data, list):
                    for item_data in data:
                        item = self._extract_from_json_ld(item_data, response.url)
                        if item:
                            items.append(item)
                # Handle single item
                elif isinstance(data, dict):
                    item = self._extract_from_json_ld(data, response.url)
                    if item:
                        items.append(item)
                        
            except json.JSONDecodeError:
                continue
        
        return items
    
    def _extract_from_json_ld(self, data: dict, url: str) -> CertificationItem:
        """Extract certification data from JSON-LD structure"""
        if not isinstance(data, dict):
            return None
        
        item_type = data.get("@type", "")
        if item_type not in ["Course", "EducationalOccupationalCredential", "DefinedTerm"]:
            return None
        
        name = data.get("name", "")
        if not name or "AWS" not in name:
            return None
        
        item = CertificationItem()
        item["title"] = name
        item["url"] = data.get("url", url)
        item["provider"] = data.get("provider", {}).get("name", "Amazon Web Services (AWS)")
        item["source_domain"] = "aws.amazon.com"
        item["summary"] = data.get("description", "")
        
        # Extract level from name or educationalLevel
        level = data.get("educationalLevel", "")
        if not level:
            level = self._determine_level(url, name)
        item["level"] = level
        
        # Cost
        if "offers" in data and isinstance(data["offers"], dict):
            price = data["offers"].get("price", "")
            currency = data["offers"].get("priceCurrency", "USD")
            if price:
                item["cost"] = f"${price} {currency}"
        
        # Duration
        if "timeRequired" in data:
            item["duration"] = data["timeRequired"]
        
        # Tags
        competencies = data.get("teaches", [])
        if isinstance(competencies, list):
            item["tags"] = competencies[:10]  # Limit tags
        else:
            item["tags"] = self._extract_tags(name, url)
        
        return item
    
    def _create_certification_item(self, slug: str, data: dict) -> CertificationItem:
        """Create a certification item from known data"""
        item = CertificationItem()
        item["title"] = data["title"]
        item["url"] = f"https://aws.amazon.com/certification/certified/{slug}/"
        item["provider"] = "Amazon Web Services (AWS)"
        item["source_domain"] = "aws.amazon.com"
        item["level"] = data["level"]
        item["cost"] = data["cost"]
        item["duration"] = data["duration"]
        
        # Generate summary
        level_desc = {
            "beginner": "Foundational certification for AWS beginners",
            "intermediate": "Associate-level certification for experienced professionals",
            "advanced": "Professional-level certification for expert practitioners",
        }
        item["summary"] = level_desc.get(data["level"], "AWS Certification")
        
        # Tags based on certification type
        tags = ["aws", "cloud", "certification"]
        if "solutions-architect" in slug:
            tags.extend(["architecture", "infrastructure"])
        elif "developer" in slug:
            tags.extend(["development", "coding", "sdk"])
        elif "sysops" in slug:
            tags.extend(["operations", "administration", "monitoring"])
        elif "devops" in slug:
            tags.extend(["devops", "cicd", "automation"])
        elif "data" in slug:
            tags.extend(["data", "analytics", "etl"])
        elif "machine-learning" in slug:
            tags.extend(["machine-learning", "ai", "ml"])
        item["tags"] = tags
        
        return item
    
    def _determine_level(self, url: str, title: str) -> str:
        """Determine certification level from URL or title"""
        url_title = (url + " " + (title or "")).lower()
        
        if "practitioner" in url_title or "cloud-practitioner" in url_title:
            return "beginner"
        elif "associate" in url_title:
            return "intermediate"
        elif "professional" in url_title or "specialty" in url_title:
            return "advanced"
        
        return "intermediate"  # Default
    
    def _extract_cost(self, text: str) -> str:
        """Extract cost from text"""
        import re
        match = re.search(r'\$[\d,]+(?:\s*(?:USD)?)?', text)
        return match.group(0) if match else "Paid"
    
    def _extract_duration(self, text: str) -> str:
        """Extract duration from text"""
        import re
        # Match patterns like "130 minutes", "2 hours", etc.
        match = re.search(r'(\d+)\s*(minutes?|hours?|mins?)', text.lower())
        if match:
            return match.group(0)
        return ""
    
    def _extract_tags(self, title: str, url: str) -> list:
        """Extract relevant tags from title and URL"""
        tags = ["aws", "cloud", "certification"]
        
        text = (title + " " + url).lower()
        
        if "solutions architect" in text:
            tags.extend(["architecture", "infrastructure", "design"])
        if "developer" in text:
            tags.extend(["development", "coding", "sdk", "api"])
        if "sysops" in text or "operations" in text:
            tags.extend(["operations", "administration", "monitoring"])
        if "devops" in text:
            tags.extend(["devops", "cicd", "automation", "deployment"])
        if "security" in text:
            tags.extend(["security", "compliance", "identity"])
        if "data" in text:
            tags.extend(["data", "analytics", "database"])
        if "machine learning" in text or "ml" in text:
            tags.extend(["machine-learning", "ai", "deep-learning"])
        if "networking" in text:
            tags.extend(["networking", "vpc", "connectivity"])
        
        return list(set(tags))  # Remove duplicates
