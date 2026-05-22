"""
Job posting scraper service

Security improvements:
- SSRF protection: only allowed job board domains can be scraped
- URL scheme restricted to https only
- Private/internal IP ranges are blocked
"""

import logging
import re
from typing import Dict, Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup, Comment
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.utils.text_cleaner import TextCleaner

logger = logging.getLogger(__name__)

# ── SSRF Protection: Allowlist of permitted job board domains ──────────────────
# Only these domains (and their subdomains) may be scraped.
# Add new domains here as needed.
ALLOWED_JOB_DOMAINS = {
    "linkedin.com",
    "indeed.com",
    "glassdoor.com",
    "monster.com",
    "ziprecruiter.com",
    "dice.com",
    "greenhouse.io",
    "lever.co",
    "workday.com",
    "smartrecruiters.com",
    "jobvite.com",
    "icims.com",
    "taleo.net",
    "myworkdayjobs.com",
    "careers.google.com",
    "jobs.apple.com",
    "amazon.jobs",
    "microsoft.com",
    "meta.com",
    "naukri.com",
    "wellfound.com",
    "angel.co",
    "weworkremotely.com",
    "remoteok.com",
    "remotive.com",
    "stackoverflow.com",
    "simplyhired.com",
    "careerbuilder.com",
}


def _validate_job_url(url: str) -> None:
    """
    Validate that a job URL is safe to fetch.

    Raises ValueError if:
    - URL scheme is not https
    - Domain is not in the allowlist
    - URL contains private/internal IP addresses
    """
    try:
        parsed = urlparse(url)
    except Exception:
        raise ValueError("Invalid URL format")

    # Only allow HTTPS
    if parsed.scheme != "https":
        raise ValueError("Only HTTPS URLs are allowed for job postings")

    hostname = parsed.hostname or ""

    # Block private/internal IP ranges (SSRF protection)
    import ipaddress
    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError("URL points to a private or internal address")
    except ValueError as e:
        if "private" in str(e) or "internal" in str(e) or "loopback" in str(e):
            raise
        # Not an IP address — continue with domain check

    # Check against allowlist (exact match or subdomain match)
    hostname_lower = hostname.lower()
    allowed = any(
        hostname_lower == domain or hostname_lower.endswith("." + domain)
        for domain in ALLOWED_JOB_DOMAINS
    )
    if not allowed:
        raise ValueError(
            f"Domain '{hostname}' is not in the list of allowed job boards. "
            "Please paste the job description text directly instead."
        )


class JobScraper:
    """Service for scraping and parsing job postings"""

    def __init__(self):
        self.settings = get_settings()
        self.text_cleaner = TextCleaner()

        # Tags to remove completely
        self.unwanted_tags = [
            'script', 'style', 'nav', 'header', 'footer',
            'aside', 'iframe', 'noscript', 'meta', 'link'
        ]

        # Common job section identifiers
        self.job_sections = [
            'responsibilities', 'requirements', 'qualifications',
            'duties', 'about', 'description', 'skills', 'experience',
            'education', 'benefits', 'what you', 'what we'
        ]

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def scrape(self, url: str) -> Dict[str, str]:
        """
        Scrape job posting from URL

        Args:
            url: Job posting URL (must be from an allowed job board domain)

        Returns:
            Dictionary with job_title, company, and clean_text

        Raises:
            ValueError: If scraping fails or URL is not allowed
        """
        # SSRF protection: validate URL before fetching
        _validate_job_url(url)

        try:
            async with httpx.AsyncClient(
                timeout=self.settings.request_timeout,
                follow_redirects=True,
            ) as client:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1'
                }
                
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                
                html_content = response.text
                
        except httpx.HTTPError as e:
            logger.warning("Failed to fetch job posting: %s", type(e).__name__)
            raise ValueError("Failed to fetch job posting. Please check the URL or paste the job description directly.")
        
        # Parse HTML
        soup = BeautifulSoup(html_content, 'lxml')
        
        # Extract job details
        job_title = self._extract_job_title(soup)
        company = self._extract_company(soup)
        
        # Clean HTML
        cleaned_soup = self._clean_html(soup)
        
        # Extract job description text
        job_text = self._extract_job_text(cleaned_soup, url)
        
        if not job_text or len(job_text) < 100:
            raise ValueError("Insufficient job posting content extracted")
        
        print(f"\n{'='*60}")
        print(f"PARSING JOB POSTING")
        print(f"{'='*60}")
        print(f"URL: {url}")
        print(f"Job Title: {job_title or 'Not detected'}")
        print(f"Company: {company or 'Not detected'}")
        print(f"\n{'='*60}")
        print(f"EXTRACTED JOB CONTENT ({len(job_text)} characters)")
        print(f"{'='*60}\n")
        print(job_text[:1000] + "..." if len(job_text) > 1000 else job_text)
        print(f"\n{'='*60}\n")
        
        return {
            'job_title': job_title,
            'company': company,
            'clean_text': job_text
        }
    
    def _extract_job_title(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract job title from page"""
        
        # Try common selectors
        selectors = [
            'h1',
            '[class*="job-title"]',
            '[class*="jobTitle"]',
            '[class*="job_title"]',
            '[id*="job-title"]',
            '[data-automation*="job-title"]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                if title and len(title) > 3:
                    return title
        
        # Try finding in meta tags
        meta_title = soup.find('meta', property='og:title')
        if meta_title and meta_title.get('content'):
            return meta_title['content']
        
        return None
    
    def _extract_company(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract company name from page"""
        
        selectors = [
            '[class*="company"]',
            '[class*="employer"]',
            '[data-automation*="company"]',
            '[id*="company"]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                company = element.get_text(strip=True)
                if company and len(company) > 1:
                    return company
        
        # Try meta tags
        meta_site = soup.find('meta', property='og:site_name')
        if meta_site and meta_site.get('content'):
            return meta_site['content']
        
        return None
    
    def _clean_html(self, soup: BeautifulSoup) -> BeautifulSoup:
        """Remove unwanted HTML elements"""
        
        # Remove unwanted tags
        for tag in self.unwanted_tags:
            for element in soup.find_all(tag):
                element.decompose()
        
        # Remove comments
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()
        
        # Remove hidden elements
        for element in soup.find_all(style=re.compile(r'display:\s*none')):
            element.decompose()
        
        for element in soup.find_all(class_=re.compile(r'hidden|hide')):
            element.decompose()
        
        return soup
    
    def _extract_job_text(self, soup: BeautifulSoup, url: str) -> str:
        """Extract main job description text"""
        
        # Platform-specific extraction
        domain = urlparse(url).netloc.lower()
        
        if 'linkedin.com' in domain:
            return self._extract_linkedin(soup)
        elif 'indeed.com' in domain:
            return self._extract_indeed(soup)
        else:
            return self._extract_generic(soup)
    
    def _extract_linkedin(self, soup: BeautifulSoup) -> str:
        """Extract job description from LinkedIn"""
        
        # LinkedIn-specific selectors
        description = soup.find('div', class_=re.compile(r'description|show-more-less'))
        
        if not description:
            description = soup.find('section', class_=re.compile(r'description'))
        
        if description:
            text = description.get_text(separator='\n', strip=True)
            return self.text_cleaner.preserve_structure(text)
        
        return self._extract_generic(soup)
    
    def _extract_indeed(self, soup: BeautifulSoup) -> str:
        """Extract job description from Indeed"""
        
        # Indeed-specific selectors
        description = soup.find('div', id='jobDescriptionText')
        
        if not description:
            description = soup.find('div', class_=re.compile(r'jobsearch-jobDescriptionText'))
        
        if description:
            text = description.get_text(separator='\n', strip=True)
            return self.text_cleaner.preserve_structure(text)
        
        return self._extract_generic(soup)
    
    def _extract_generic(self, soup: BeautifulSoup) -> str:
        """Generic extraction for any job site"""
        
        # Try to find main content area
        main_content = (
            soup.find('main') or
            soup.find('article') or
            soup.find('div', role='main') or
            soup.find('div', class_=re.compile(r'job|description|posting|content', re.I))
        )
        
        if main_content:
            text = main_content.get_text(separator='\n', strip=True)
            cleaned = self.text_cleaner.preserve_structure(text)
            
            # If text is too short, fall back to body
            if len(cleaned) > 200:
                return cleaned
        
        # Fallback: get body text and filter
        body = soup.find('body')
        if body:
            text = body.get_text(separator='\n', strip=True)
            return self.text_cleaner.preserve_structure(text)
        
        raise ValueError("Could not extract job description text")