"""
Spider for scraping MDN Web Docs learning resources.

This spider extracts documentation and tutorial information from MDN.
MDN (Mozilla Developer Network) is the official documentation for web technologies.

Sources:
- https://developer.mozilla.org/en-US/docs/Web
- https://developer.mozilla.org/en-US/docs/Learn
"""

import json
import logging
from urllib.parse import urljoin, urlparse

import scrapy
from scrapy.http import Response

from resumex_scraper.items import ResourceItem

logger = logging.getLogger(__name__)


class MDNDocsSpider(scrapy.Spider):
    """
    Spider for MDN Web Docs resources.
    
    Extracts documentation and tutorial details including:
    - Resource name and category
    - Description and learning path
    - Difficulty level
    - Official URL
    """
    
    name = "mdn_docs"
    allowed_domains = ["developer.mozilla.org"]
    
    start_urls = [
        "https://developer.mozilla.org/en-US/docs/Web",
        "https://developer.mozilla.org/en-US/docs/Learn",
    ]
    
    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_START_DELAY": 1,
        "AUTOTHROTTLE_MAX_DELAY": 10,
    }
    
    # Max pages to crawl per section
    max_pages = 50
    pages_crawled = 0
    
    # Track seen URLs to avoid duplicates
    seen_urls = set()
    
    # Key learning paths on MDN
    LEARNING_PATHS = {
        "/docs/Learn/HTML": {
            "title": "Learn HTML",
            "level": "beginner",
            "tags": ["html", "web", "frontend", "beginner"],
        },
        "/docs/Learn/CSS": {
            "title": "Learn CSS",
            "level": "beginner",
            "tags": ["css", "web", "frontend", "styling", "beginner"],
        },
        "/docs/Learn/JavaScript": {
            "title": "Learn JavaScript",
            "level": "beginner",
            "tags": ["javascript", "js", "web", "frontend", "backend", "programming", "beginner"],
        },
        "/docs/Learn/Front-end_web_developer": {
            "title": "Front-end Web Developer Path",
            "level": "beginner",
            "tags": ["frontend", "html", "css", "javascript", "web", "career-path", "beginner"],
        },
        "/docs/Web/API": {
            "title": "Web APIs Documentation",
            "level": "intermediate",
            "tags": ["api", "web-api", "javascript", "dom", "browser", "reference"],
        },
        "/docs/Web/HTTP": {
            "title": "HTTP Documentation",
            "level": "intermediate",
            "tags": ["http", "networking", "protocol", "web", "reference"],
        },
        "/docs/Web/Performance": {
            "title": "Web Performance Documentation",
            "level": "advanced",
            "tags": ["performance", "optimization", "web", "advanced"],
        },
        "/docs/Web/Accessibility": {
            "title": "Web Accessibility Documentation",
            "level": "intermediate",
            "tags": ["accessibility", "a11y", "wcag", "web", "inclusive-design"],
        },
        "/docs/Web/Security": {
            "title": "Web Security Documentation",
            "level": "intermediate",
            "tags": ["security", "web-security", "https", "cors", "authentication"],
        },
    }
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.seen_urls = set()
        self.pages_crawled = 0
    
    def parse(self, response: Response):
        """Parse main documentation pages"""
        logger.info(f"Parsing MDN page: {response.url}")
        
        if self.pages_crawled >= self.max_pages:
            logger.info(f"Reached max pages limit ({self.max_pages})")
            return
        
        self.pages_crawled += 1
        path = urlparse(response.url).path
        
        # First yield the current page as a resource
        yield self._parse_resource_page(response)
        
        # Extract links to sub-pages
        for link in response.css('a[href^="/en-US/docs/"]'):
            if self.pages_crawled >= self.max_pages:
                break
            
            href = link.css("::attr(href)").get()
            if not href:
                continue
            
            # Skip certain patterns
            if any(x in href for x in ["$", "#", "?", ".json"]):
                continue
            
            url = urljoin(response.url, href)
            
            # Skip if already seen
            if url in self.seen_urls:
                continue
            self.seen_urls.add(url)
            
            # Only follow certain doc types
            if self._should_follow(href):
                yield scrapy.Request(
                    url=url,
                    callback=self.parse_resource_detail,
                )
    
    def parse_resource_detail(self, response: Response):
        """Parse individual documentation page"""
        if self.pages_crawled >= self.max_pages:
            return
        
        self.pages_crawled += 1
        
        # Try to extract from JSON-LD
        json_ld = response.css('script[type="application/ld+json"]::text').getall()
        for script in json_ld:
            try:
                data = json.loads(script)
                if isinstance(data, dict):
                    item = self._extract_from_json_ld(data, response.url)
                    if item:
                        yield item
                        return
            except json.JSONDecodeError:
                continue
        
        # Fallback to HTML parsing
        yield self._parse_resource_page(response)
    
    def _parse_resource_page(self, response: Response) -> ResourceItem:
        """Parse a documentation page into a ResourceItem"""
        path = urlparse(response.url).path
        
        item = ResourceItem()
        
        # Check if it's a known learning path
        known = self.LEARNING_PATHS.get(path)
        
        if known:
            item["title"] = known["title"]
            item["level"] = known["level"]
            item["tags"] = known["tags"].copy()
        else:
            # Extract from page
            item["title"] = self._extract_title(response)
            item["level"] = self._determine_level(response.url, item["title"])
            item["tags"] = self._extract_tags(response.url, item["title"])
        
        item["url"] = response.url
        item["provider"] = "MDN Web Docs (Mozilla)"
        item["source_domain"] = "developer.mozilla.org"
        item["cost"] = "free"
        item["summary"] = self._extract_summary(response)
        
        # Add popularity signals
        item["popularity_signals"] = {
            "source_reputation": "official",
            "is_maintained": True,
        }
        
        return item
    
    def _extract_from_json_ld(self, data: dict, url: str) -> ResourceItem:
        """Extract resource data from JSON-LD"""
        if data.get("@type") not in ["Article", "TechArticle", "WebPage"]:
            return None
        
        item = ResourceItem()
        item["title"] = data.get("headline", data.get("name", "MDN Documentation"))
        item["url"] = data.get("url", url)
        item["provider"] = "MDN Web Docs (Mozilla)"
        item["source_domain"] = "developer.mozilla.org"
        item["summary"] = data.get("description", "")[:500]
        item["cost"] = "free"
        item["level"] = self._determine_level(url, item["title"])
        item["tags"] = self._extract_tags(url, item["title"])
        item["popularity_signals"] = {
            "source_reputation": "official",
            "is_maintained": True,
        }
        
        return item
    
    def _extract_title(self, response: Response) -> str:
        """Extract page title"""
        # Try JSON-LD first
        json_ld = response.css('script[type="application/ld+json"]::text').get()
        if json_ld:
            try:
                data = json.loads(json_ld)
                if isinstance(data, dict):
                    title = data.get("headline") or data.get("name")
                    if title:
                        return title.strip()
            except json.JSONDecodeError:
                pass
        
        # Fallback to HTML
        title = response.css("h1::text").get()
        if title:
            return title.strip()
        
        # Use page title
        title = response.css("title::text").get()
        if title:
            # Clean up MDN suffix
            title = title.replace(" - MDN Web Docs", "").strip()
            return title
        
        return "MDN Documentation"
    
    def _extract_summary(self, response: Response) -> str:
        """Extract page summary/description"""
        # Try meta description
        summary = response.css('meta[name="description"]::attr(content)').get()
        if summary:
            return summary.strip()[:500]
        
        # Try first paragraph
        summary = response.css("article p::text, .main-page-content p::text").get()
        if summary:
            return summary.strip()[:500]
        
        return "Official MDN Web Documentation"
    
    def _determine_level(self, url: str, title: str) -> str:
        """Determine difficulty level from URL and title"""
        path = urlparse(url).path.lower()
        text = (title + " " + path).lower()
        
        # Check for beginner indicators
        if "/learn/" in path or "beginner" in text or "getting started" in text:
            return "beginner"
        
        # Check for advanced indicators
        advanced_keywords = ["advanced", "performance", "internals", "architecture"]
        if any(kw in text for kw in advanced_keywords):
            return "advanced"
        
        # API and reference docs are intermediate
        if "/api/" in path or "/reference/" in path:
            return "intermediate"
        
        return "intermediate"
    
    def _extract_tags(self, url: str, title: str) -> list:
        """Extract relevant tags from URL and title"""
        tags = ["mdn", "documentation", "web", "mozilla"]
        
        path = urlparse(url).path.lower()
        text = (title + " " + path).lower()
        
        # Technology tags
        if "html" in text:
            tags.extend(["html", "markup", "frontend"])
        if "css" in text:
            tags.extend(["css", "styling", "frontend", "design"])
        if "javascript" in text or "js" in text:
            tags.extend(["javascript", "js", "programming", "frontend", "backend"])
        if "typescript" in text:
            tags.extend(["typescript", "javascript"])
        if "react" in text:
            tags.extend(["react", "frontend", "framework"])
        if "vue" in text:
            tags.extend(["vue", "frontend", "framework"])
        if "angular" in text:
            tags.extend(["angular", "frontend", "framework"])
        if "node" in text:
            tags.extend(["nodejs", "backend", "javascript"])
        if "api" in text:
            tags.extend(["api", "web-api", "javascript"])
        if "http" in text:
            tags.extend(["http", "networking", "protocol"])
        if "security" in text:
            tags.extend(["security", "web-security"])
        if "accessibility" in text or "a11y" in text:
            tags.extend(["accessibility", "a11y", "wcag", "inclusive"])
        if "performance" in text:
            tags.extend(["performance", "optimization"])
        if "responsive" in text:
            tags.extend(["responsive", "mobile", "design"])
        if "svg" in text:
            tags.extend(["svg", "graphics", "vector"])
        if "canvas" in text:
            tags.extend(["canvas", "graphics", "animation"])
        if "webgl" in text:
            tags.extend(["webgl", "graphics", "3d"])
        if "pwa" in text or "progressive" in text:
            tags.extend(["pwa", "progressive-web-app", "offline"])
        if "wasm" in text or "webassembly" in text:
            tags.extend(["webassembly", "wasm", "performance"])
        
        return list(set(tags))
    
    def _should_follow(self, href: str) -> bool:
        """Determine if we should follow this link"""
        # Only follow English docs
        if not href.startswith("/en-US/"):
            return False
        
        # Follow specific sections
        allowed_prefixes = [
            "/en-US/docs/Web/",
            "/en-US/docs/Learn/",
        ]
        
        # Skip certain patterns
        skip_patterns = [
            "/Games/",
            "/Archive/",
            "/MDN/",
            "/Glossary/",
            "/Tools/",
            "/Firefox/",
            "/SpiderMonkey/",
            "/Thunderbird/",
            "/SeaMonkey/",
        ]
        
        if any(pattern in href for pattern in skip_patterns):
            return False
        
        return any(href.startswith(prefix) for prefix in allowed_prefixes)
