"""
Spider for scraping GitHub project ideas from topic pages.

This spider extracts project information from GitHub topic pages.
It respects robots.txt and uses conservative throttling.

Sources:
- https://github.com/topics/*
- Popular repository listings for learning

Note: This spider only scrapes public topic pages and repository listings.
It does not scrape private content or bypass any anti-bot measures.
"""

import json
import logging
from urllib.parse import urljoin, urlparse, parse_qs

import scrapy
from scrapy.http import Response

from resumex_scraper.items import ProjectItem

logger = logging.getLogger(__name__)


class GitHubProjectsSpider(scrapy.Spider):
    """
    Spider for GitHub project ideas from topic pages.
    
    Extracts project/repository information including:
    - Project name and description
    - Primary language and topics
    - Star count and popularity signals
    - Official URL
    
    These serve as "project ideas" for users to study and learn from.
    """
    
    name = "github_projects"
    allowed_domains = ["github.com"]
    
    # Start with popular topics relevant to job seekers
    start_urls = [
        "https://github.com/topics/react",
        "https://github.com/topics/python",
        "https://github.com/topics/machine-learning",
        "https://github.com/topics/data-science",
        "https://github.com/topics/web-development",
        "https://github.com/topics/full-stack",
        "https://github.com/topics/backend",
        "https://github.com/topics/frontend",
        "https://github.com/topics/devops",
        "https://github.com/topics/cloud-computing",
    ]
    
    custom_settings = {
        "DOWNLOAD_DELAY": 2,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_START_DELAY": 2,
        "AUTOTHROTTLE_MAX_DELAY": 30,
        "ROBOTSTXT_OBEY": True,
    }
    
    # Max repositories to extract per topic
    max_per_topic = 10
    
    # Track stats
    repos_extracted = 0
    max_total_repos = 100
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.repos_extracted = 0
    
    def parse(self, response: Response):
        """Parse GitHub topic page for repositories"""
        if self.repos_extracted >= self.max_total_repos:
            logger.info(f"Reached max total repos limit ({self.max_total_repos})")
            return
        
        topic = self._extract_topic(response.url)
        logger.info(f"Parsing GitHub topic page: {topic}")
        
        # Extract topic description
        topic_description = response.css('h2 + p::text, .topic-description::text').get()
        
        # Extract repository cards
        repo_cards = response.css('article.border, .repo-list-item, [data-testid="grid"] > div')
        
        extracted_in_page = 0
        for card in repo_cards:
            if extracted_in_page >= self.max_per_topic:
                break
            if self.repos_extracted >= self.max_total_repos:
                break
            
            item = self._extract_repo_from_card(card, response.url, topic)
            if item:
                self.repos_extracted += 1
                extracted_in_page += 1
                yield item
        
        # Follow pagination if available
        next_page = response.css('a[rel="next"]::attr(href)').get()
        if next_page and self.repos_extracted < self.max_total_repos:
            yield scrapy.Request(
                url=urljoin(response.url, next_page),
                callback=self.parse,
            )
    
    def _extract_repo_from_card(self, card, base_url: str, topic: str) -> ProjectItem:
        """Extract repository information from a card element"""
        try:
            # Try multiple selectors for repo name
            repo_link = card.css('h3 a::attr(href)').get()
            if not repo_link:
                repo_link = card.css('a[href*="/"]::attr(href)').get()
            
            if not repo_link:
                return None
            
            # Clean up the link
            repo_link = repo_link.split('?')[0]  # Remove query params
            if not repo_link.startswith('/'):
                repo_link = '/' + repo_link
            
            url = urljoin("https://github.com", repo_link)
            
            # Extract repo name
            repo_name = card.css('h3 a::text').get()
            if not repo_name:
                repo_name = repo_link.strip('/').split('/')[-1]
            repo_name = repo_name.strip()
            
            # Skip if not a valid repo
            if '/' not in repo_link.strip('/'):
                return None
            
            item = ProjectItem()
            item["title"] = f"{repo_name} - GitHub Project"
            item["url"] = url
            item["provider"] = "GitHub"
            item["source_domain"] = "github.com"
            
            # Description
            description = card.css('p::text').get()
            if description:
                item["summary"] = description.strip()
            else:
                item["summary"] = f"Popular {topic} project on GitHub"
            
            # Language
            language = card.css('[itemprop="programmingLanguage"]::text').get()
            if not language:
                language = card.css('span:contains("language") + span::text').get()
            
            # Extract popularity signals
            stars = self._extract_count(card, 'stars')
            forks = self._extract_count(card, 'forks')
            
            item["popularity_signals"] = {
                "stars": stars,
                "forks": forks,
                "topic": topic,
                "language": language.strip() if language else None,
            }
            
            # Tags
            tags = [topic, "github", "open-source"]
            if language:
                tags.append(language.lower())
            
            # Add more tags based on topic
            topic_tags = self._get_topic_tags(topic)
            tags.extend(topic_tags)
            
            item["tags"] = list(set(tags))
            
            # Level based on complexity signals
            item["level"] = self._determine_level(stars, forks)
            
            # Cost is always free for open source
            item["cost"] = "free"
            
            # Duration is estimated
            item["duration"] = self._estimate_duration(item["level"])
            
            return item
            
        except Exception as e:
            logger.warning(f"Error extracting repo from card: {e}")
            return None
    
    def _extract_count(self, card, metric: str) -> int:
        """Extract count (stars/forks) from card"""
        # Try multiple selectors
        selectors = [
            f'a[href*="{metric}"]::text',
            f'.Label:contains("{metric}") + span::text',
            f'span:contains("{metric}")::text',
        ]
        
        for selector in selectors:
            text = card.css(selector).get()
            if text:
                return self._parse_count(text)
        
        return 0
    
    def _parse_count(self, text: str) -> int:
        """Parse count text like '1.5k' or '2.3m' into number"""
        text = text.strip().lower().replace(',', '')
        
        try:
            if 'k' in text:
                return int(float(text.replace('k', '')) * 1000)
            elif 'm' in text:
                return int(float(text.replace('m', '')) * 1000000)
            else:
                return int(text)
        except ValueError:
            return 0
    
    def _extract_topic(self, url: str) -> str:
        """Extract topic name from URL"""
        path = urlparse(url).path
        parts = path.strip('/').split('/')
        return parts[-1] if parts else "project"
    
    def _get_topic_tags(self, topic: str) -> list:
        """Get relevant tags for a topic"""
        topic_tag_map = {
            "react": ["react", "frontend", "javascript", "ui", "framework"],
            "python": ["python", "programming", "backend", "scripting"],
            "machine-learning": ["machine-learning", "ml", "ai", "data-science", "python"],
            "data-science": ["data-science", "analytics", "python", "visualization"],
            "web-development": ["web", "full-stack", "frontend", "backend"],
            "full-stack": ["full-stack", "web", "frontend", "backend"],
            "backend": ["backend", "api", "server", "database"],
            "frontend": ["frontend", "ui", "ux", "web"],
            "devops": ["devops", "cicd", "infrastructure", "automation"],
            "cloud-computing": ["cloud", "aws", "azure", "gcp", "infrastructure"],
            "vue": ["vue", "frontend", "javascript", "framework"],
            "angular": ["angular", "frontend", "typescript", "framework"],
            "nodejs": ["nodejs", "backend", "javascript", "server"],
            "docker": ["docker", "containers", "devops", "deployment"],
            "kubernetes": ["kubernetes", "k8s", "containers", "orchestration"],
            "tensorflow": ["tensorflow", "machine-learning", "deep-learning", "python"],
            "pytorch": ["pytorch", "machine-learning", "deep-learning", "python"],
        }
        
        return topic_tag_map.get(topic.lower(), [topic])
    
    def _determine_level(self, stars: int, forks: int) -> str:
        """Determine project difficulty level based on popularity"""
        # More popular projects tend to be more complex
        if stars > 10000:
            return "advanced"
        elif stars > 1000:
            return "intermediate"
        else:
            return "beginner"
    
    def _estimate_duration(self, level: str) -> str:
        """Estimate time to study/learn from the project"""
        duration_map = {
            "beginner": "1-2 weeks",
            "intermediate": "2-4 weeks",
            "advanced": "1-2 months",
        }
        return duration_map.get(level, "2-4 weeks")
