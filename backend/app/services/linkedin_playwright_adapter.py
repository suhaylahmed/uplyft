"""
LinkedIn Playwright Adapter — browser-based LinkedIn job scraping.

This adapter replaces the HTTP-request-based LinkedIn fetching layer
with a Playwright-based approach that uses the persistent browser pool.

STRATEGY (Phase 9 compliance):
- Scrapes LinkedIn's GUEST-ACCESSIBLE job search pages only
- Uses public URLs: linkedin.com/jobs/search/?keywords=...
- Does NOT require authentication or login
- Avoids infinite pagination (max 2 pages / 50 results)
- Minimal navigation — only loads search results and extracts data
- Human-like timing with randomized delays

INTEGRATION:
This adapter is called as a FALLBACK when JobSpy fails to return
LinkedIn results. It does NOT replace JobSpy entirely — JobSpy remains
the primary engine for all sites. This adapter supplements LinkedIn-
specific scraping when bot detection blocks JobSpy's HTTP requests.

OUTPUT:
Returns results in the same normalized format as JobSpy rows so they
can be seamlessly merged with other results.
"""

import asyncio
import logging
import random
import re
import time
import uuid
from typing import List
from urllib.parse import urlencode

from app.services.scraper_browser_pool import get_browser_pool
from app.services.scraper_metrics import ScraperMetrics

logger = logging.getLogger("scraper.linkedin_playwright")

# LinkedIn guest search URL base.
_SEARCH_BASE_URL = "https://www.linkedin.com/jobs/search/"

_LINKEDIN_JOB_TYPE_PARAM = {
    "fulltime": "F",
    "full-time": "F",
    "full_time": "F",
    "parttime": "P",
    "part-time": "P",
    "part_time": "P",
    "internship": "I",
    "intern": "I",
}

_LINKEDIN_WORK_MODE_PARAM = {
    "onsite": "1",
    "on-site": "1",
    "on_site": "1",
    "remote": "2",
    "hybrid": "3",
}

# Maximum pages to scrape (anti-aggressive crawling)
_MAX_PAGES = 2
# Maximum results to extract per page
_MAX_PER_PAGE = 25
# Wait for content timeout
_PAGE_LOAD_TIMEOUT = 30_000  # ms


class LinkedInPlaywrightAdapter:
    """
    Scrape LinkedIn job listings using Playwright browser pool.

    This is a fallback adapter — used only when JobSpy's HTTP-based
    LinkedIn scraping fails due to bot detection.
    """

    def __init__(self) -> None:
        self._metrics = ScraperMetrics()

    async def search_jobs(
        self,
        keywords: str,
        location: str = "United States",
        max_results: int = 25,
        job_type: str = "all",
        work_mode: str = "all",
    ) -> List[dict]:
        """
        Search LinkedIn for job listings.

        Parameters
        ----------
        keywords   : Job title / search term
        location   : Location string
        max_results: Maximum results to return
        job_type   : Job type filter from the frontend
        work_mode  : Work mode filter from the frontend

        Returns
        -------
        List of normalized job dicts matching JobSpy output format.
        """
        pool = get_browser_pool()
        if not pool.is_available:
            logger.warning("Browser pool not available, cannot scrape LinkedIn")
            return []

        start = time.time()
        all_jobs: List[dict] = []
        seen_urls: set = set()

        try:
            async with pool.acquire() as ctx:
                page = await ctx.new_page()

                try:
                    # Navigate to search page
                    url = self._build_search_url(keywords, location, job_type, work_mode)
                    logger.info("LinkedIn Playwright: navigating to %s", url[:100])

                    await page.goto(url, wait_until="domcontentloaded", timeout=_PAGE_LOAD_TIMEOUT)

                    # Random initial delay — simulate human reading
                    await asyncio.sleep(random.uniform(2.0, 4.0))

                    # Check for anti-bot challenges
                    if await self._detect_block(page):
                        logger.warning("LinkedIn Playwright: bot detection triggered")
                        self._metrics.record_request(
                            "linkedin", time.time() - start, success=False,
                            blocked=True,
                        )
                        return []

                    # Extract jobs from current page
                    page_jobs = await self._extract_jobs(page)
                    for job in page_jobs:
                        job_url = job.get("job_url", "")
                        if job_url and job_url not in seen_urls:
                            seen_urls.add(job_url)
                            all_jobs.append(job)

                    # Scroll for more results (LinkedIn lazy-loads)
                    if len(all_jobs) < max_results:
                        more_jobs = await self._scroll_and_extract(page, seen_urls)
                        all_jobs.extend(more_jobs)

                    duration_ms = (time.time() - start) * 1000
                    self._metrics.record_request(
                        "linkedin", duration_ms, success=True,
                    )
                    logger.info(
                        "LinkedIn Playwright: extracted %d jobs in %.1fs",
                        len(all_jobs), time.time() - start,
                    )

                finally:
                    await page.close()

        except RuntimeError as exc:
            logger.warning("LinkedIn Playwright adapter error: %s", exc)
            return []
        except Exception as exc:
            duration_ms = (time.time() - start) * 1000
            self._metrics.record_request(
                "linkedin", duration_ms, success=False,
                error=str(exc),
            )
            logger.error("LinkedIn Playwright scrape failed: %s", exc)
            return []

        return all_jobs[:max_results]

    @staticmethod
    def _build_search_url(
        keywords: str,
        location: str,
        job_type: str = "all",
        work_mode: str = "all",
    ) -> str:
        params = {
            "keywords": keywords,
            "location": location,
            "f_TPR": "r604800",
        }

        job_type_param = _LINKEDIN_JOB_TYPE_PARAM.get((job_type or "").strip().lower())
        if job_type_param:
            params["f_JT"] = job_type_param

        work_mode_param = _LINKEDIN_WORK_MODE_PARAM.get((work_mode or "").strip().lower())
        if work_mode_param:
            params["f_WT"] = work_mode_param

        return f"{_SEARCH_BASE_URL}?{urlencode(params)}"

    async def _detect_block(self, page) -> bool:
        """Check if LinkedIn is showing an anti-bot challenge."""
        try:
            content = await page.content()
            block_indicators = [
                "authwall",
                "captcha",
                "security verification",
                "unusual activity",
                "Let's do a quick security check",
                "challenge-page",
                "cf-challenge",
            ]
            content_lower = content.lower()
            for indicator in block_indicators:
                if indicator.lower() in content_lower:
                    self._metrics.record_request(
                        "linkedin", 0, success=False, captcha=True,
                    )
                    return True
            return False
        except Exception:
            return True

    async def _extract_jobs(self, page) -> List[dict]:
        """Extract job cards from the current page."""
        jobs = []

        try:
            # Wait for job cards to appear
            await page.wait_for_selector(
                ".base-card, .job-search-card, .jobs-search__results-list li",
                timeout=10_000,
            )
        except Exception:
            logger.debug("No job cards found on page")
            return []

        try:
            # Extract using JavaScript for reliability
            raw_jobs = await page.evaluate("""
                async () => {
                    const cards = Array.from(document.querySelectorAll(
                        '.base-card, .job-search-card, .base-search-card'
                    ));
                    
                    const results = [];
                    for (const card of cards) {
                        try {
                            const titleEl = card.querySelector(
                                '.base-search-card__title, .job-search-card__title, h3'
                            );
                            const companyEl = card.querySelector(
                                '.base-search-card__subtitle, .job-search-card__company-name, h4 a'
                            );
                            const locationEl = card.querySelector(
                                '.job-search-card__location, .base-search-card__metadata span'
                            );
                            const linkEl = card.querySelector('a.base-card__full-link, a[href*="/jobs/view/"]');
                            const dateEl = card.querySelector('time');

                            const url = linkEl ? linkEl.href : '';
                            let description = '';
                            let employmentType = '';
                            
                            // Sequentially fetch job description with delay
                            if (url) {
                                const idMatch = url.match(/\\/view\\/(\\d+)/) || url.match(/-(\\d+)(\\?|$)/);
                                if (idMatch && idMatch[1]) {
                                    const jobId = idMatch[1];
                                    try {
                                        const res = await fetch(`https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/${jobId}`);
                                        if (res.ok) {
                                            const html = await res.text();
                                            const doc = new DOMParser().parseFromString(html, 'text/html');
                                            const descEl = doc.querySelector(
                                                '.show-more-less-html__markup, .description__text, .jobs-description__content, section.description, .description'
                                            );
                                            if (descEl) {
                                                description = descEl.innerText.trim();
                                            }
                                            const criteriaItems = Array.from(doc.querySelectorAll('.description__job-criteria-item'));
                                            for (const item of criteriaItems) {
                                                const label = (item.querySelector('h3')?.innerText || '').trim().toLowerCase();
                                                const value = (item.querySelector('span')?.innerText || '').trim();
                                                if (label.includes('employment type')) {
                                                    employmentType = value;
                                                }
                                            }
                                        }
                                        // Small human-like delay to avoid 429 Too Many Requests
                                        await new Promise(r => setTimeout(r, 200 + Math.random() * 300));
                                    } catch(e) {}
                                }
                            }

                            if (titleEl) {
                                results.push({
                                    title: titleEl.textContent.trim(),
                                    company: companyEl ? companyEl.textContent.trim() : '',
                                    location: locationEl ? locationEl.textContent.trim() : '',
                                    url: url,
                                    date: dateEl ? dateEl.getAttribute('datetime') : '',
                                    description: description,
                                    employmentType: employmentType
                                });
                            }
                        } catch(e) {}
                    }
                    return results;
                }
            """)

            for raw in raw_jobs:
                if not raw.get("title"):
                    continue

                job = self._normalize_job(raw)
                jobs.append(job)

        except Exception as exc:
            logger.warning("Failed to extract job cards: %s", exc)

        return jobs

    async def _scroll_and_extract(self, page, seen_urls: set) -> List[dict]:
        """Scroll down to trigger lazy loading and extract more jobs."""
        new_jobs = []

        try:
            # Scroll down gradually (human-like)
            for scroll_step in range(3):
                await page.evaluate("window.scrollBy(0, 600)")
                await asyncio.sleep(random.uniform(1.0, 2.5))

            # Try clicking "See more jobs" button if present
            try:
                see_more = page.locator("button.infinite-scroller__show-more-button, button:has-text('See more jobs')")
                if await see_more.count() > 0:
                    await see_more.first.click()
                    await asyncio.sleep(random.uniform(2.0, 4.0))
            except Exception:
                pass

            # Extract new jobs after scrolling
            page_jobs = await self._extract_jobs(page)
            for job in page_jobs:
                job_url = job.get("job_url", "")
                if job_url and job_url not in seen_urls:
                    seen_urls.add(job_url)
                    new_jobs.append(job)

        except Exception as exc:
            logger.debug("Scroll extraction error: %s", exc)

        return new_jobs

    @staticmethod
    def _normalize_job(raw: dict) -> dict:
        """
        Normalize a raw extracted job into the JobSpy-compatible format.

        This ensures the output matches what job_search_service.py expects
        so LinkedIn Playwright results can be seamlessly merged.
        """
        title = raw.get("title", "Unknown Position").strip()
        company = raw.get("company", "Unknown Company").strip()
        location = raw.get("location", "").strip()
        url = raw.get("url", "").strip()
        date_posted = raw.get("date", "")
        description = raw.get("description", "").strip()
        job_type = raw.get("employmentType", "").strip()

        # Clean URL (remove tracking params)
        if url and "?" in url:
            url = url.split("?")[0]

        # Detect remote from location
        is_remote = bool(re.search(r'\bremote\b', f"{location} {description[:500]}", re.IGNORECASE))

        # Generate a stable ID from URL
        if url:
            job_id = f"li_{url.rstrip('/').split('/')[-1]}"
        else:
            job_id = f"li_{uuid.uuid4().hex[:12]}"

        return {
            "id": job_id,
            "title": title,
            "company": company,
            "location": location,
            "description": description,
            "job_url": url,
            "site": "linkedin",
            "date_posted": date_posted[:10] if date_posted else "N/A",
            "salary": "Not specified",
            "is_remote": is_remote,
            "job_type": job_type,
            "work_mode": "Remote" if is_remote else "",
        }


# ---------------------------------------------------------------------------
# Module-level convenience function
# ---------------------------------------------------------------------------

async def scrape_linkedin_jobs(
    keywords: str,
    location: str = "United States",
    max_results: int = 25,
    job_type: str = "all",
    work_mode: str = "all",
) -> List[dict]:
    """
    Convenience function to scrape LinkedIn jobs via Playwright.

    Returns normalized job dicts compatible with JobSpy format.
    Returns empty list if browser pool is unavailable.
    """
    adapter = LinkedInPlaywrightAdapter()
    return await adapter.search_jobs(keywords, location, max_results, job_type, work_mode)
