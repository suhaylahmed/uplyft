"""
Job Search API Service
Integrates with JSearch API (via RapidAPI) to fetch real job listings.
All filters (employment type, remote, experience) are applied server-side.
"""

import logging
import os
from typing import Dict, List, Any, Optional
import httpx

logger = logging.getLogger(__name__)


class JobSearchAPI:
    """Service for searching real job listings via JSearch RapidAPI."""

    BASE_URL = "https://jsearch.p.rapidapi.com"
    API_HOST = "jsearch.p.rapidapi.com"

    def __init__(self):
        self.api_key = os.getenv("RAPIDAPI_KEY", "")
        if not self.api_key:
            from app.config import get_settings
            self.api_key = getattr(get_settings(), "rapidapi_key", "")
        logger.info("JobSearchAPI (JSearch) initialized. Key present: %s", bool(self.api_key))

    async def search_jobs(
        self,
        query: str,
        country: Optional[str] = None,
        location: Optional[str] = None,
        page: int = 1,
        num_pages: int = 5,
        remote_jobs_only: bool = False,
        employment_types: Optional[str] = None,
        job_requirements: Optional[str] = None,
        radius: int = 100,
    ) -> Dict[str, Any]:
        """
        Search for jobs using JSearch API with all filters applied server-side.
        Fetches multiple pages and deduplicates results.
        """
        if not self.api_key:
            raise ValueError("RAPIDAPI_KEY environment variable not set")

        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": self.API_HOST,
        }

        all_jobs: List[Dict] = []
        seen_ids: set = set()

        async with httpx.AsyncClient(timeout=30.0) as client:
            for pg in range(1, num_pages + 1):
                params: Dict[str, str] = {
                    "query": query,
                    "page": str(pg),
                    "num_pages": "1",
                }
                if remote_jobs_only:
                    params["remote_jobs_only"] = "true"
                if employment_types:
                    params["employment_types"] = employment_types
                if job_requirements:
                    params["job_requirements"] = job_requirements
                if radius and radius != 100:
                    params["radius"] = str(radius)

                logger.info("JSearch page=%d query='%s' filters={emp=%s, remote=%s, req=%s}",
                            pg, query, employment_types, remote_jobs_only, job_requirements)

                try:
                    resp = await client.get(f"{self.BASE_URL}/search", headers=headers, params=params)

                    if resp.status_code == 429:
                        if pg == 1:
                            raise ValueError("JSearch rate limit exceeded. Please check your RapidAPI quota.")
                        logger.warning("JSearch rate limit hit on page %d. Returning partial results.", pg)
                        break
                    if resp.status_code != 200:
                        logger.error("JSearch %d: %s", resp.status_code, resp.text[:300])
                        if pg == 1:
                            raise ValueError(f"JSearch API returned status {resp.status_code}")
                        break

                    result = resp.json()
                    page_jobs = result.get("data", []) if isinstance(result, dict) else []

                    if not page_jobs:
                        break

                    for job in page_jobs:
                        if not isinstance(job, dict):
                            continue
                        jid = job.get("job_id", "")
                        if jid and jid not in seen_ids:
                            seen_ids.add(jid)
                            all_jobs.append(job)

                    logger.info("Page %d: %d jobs (%d unique total)", pg, len(page_jobs), len(all_jobs))

                except ValueError:
                    raise
                except httpx.HTTPError as e:
                    logger.error("HTTP error page %d: %s", pg, e)
                    if pg == 1:
                        raise
                    break

        logger.info("JSearch total: %d unique jobs", len(all_jobs))
        return {"data": all_jobs}

    async def get_job_details(self, job_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific job."""
        if not self.api_key:
            raise ValueError("RAPIDAPI_KEY environment variable not set")

        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": self.API_HOST,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self.BASE_URL}/job-details",
                headers=headers,
                params={"job_id": job_id},
            )
            resp.raise_for_status()
            return resp.json()

    def transform_to_job_listing(
        self,
        job_data: Dict[str, Any],
        matching_skills: List[str] = None,
        ats_keywords: List[str] = None,
        ats_matched_keywords: List[str] = None,
        ats_match_percentage: int = 0,
        interview_probability: int = 0,
        skills_match_percentage: int = 0,
        total_resume_skills: int = 0,
        total_matched_skills: int = 0
    ) -> Dict[str, Any]:
        """
        Transform normalized job data to our JobListing format.

        All scoring metrics are pre-computed by JobMatcher and passed through.
        """
        if matching_skills is None:
            matching_skills = []
        if ats_keywords is None:
            ats_keywords = []
        if ats_matched_keywords is None:
            ats_matched_keywords = []

        if isinstance(job_data, str):
            import json
            job_data = json.loads(job_data)

        if not isinstance(job_data, dict):
            logger.warning("job_data is not a dict, it's %s", type(job_data))
            job_data = {}

        # Extract required skills from job highlights
        job_highlights = job_data.get('job_highlights', {}) or {}
        required_skills = []
        if isinstance(job_highlights, dict):
            for section_key in ['Qualifications', 'Requirements', 'Responsibilities']:
                items = job_highlights.get(section_key, [])
                if isinstance(items, list):
                    for qual in items[:5]:
                        if isinstance(qual, str):
                            words = qual.lower().split()
                            for word in words:
                                if len(word) > 3 and word not in ['with', 'have', 'must', 'will', 'able', 'years', 'experience']:
                                    required_skills.append(word.capitalize())
        elif isinstance(job_highlights, list):
            for highlight in job_highlights:
                if isinstance(highlight, dict) and highlight.get('title', '').lower() in ['qualifications', 'requirements', 'skills']:
                    items = highlight.get('items', [])
                    if isinstance(items, list):
                        for qual in items[:5]:
                            words = str(qual).lower().split()
                            for word in words:
                                if len(word) > 3 and word not in ['with', 'have', 'must', 'will', 'able', 'years', 'experience']:
                                    required_skills.append(word.capitalize())
        required_skills = list(set(required_skills))[:8]

        clamped_skills = max(0, min(skills_match_percentage, 100))
        clamped_ats = max(0, min(ats_match_percentage, 100))
        clamped_interview = max(0, min(interview_probability, 100))

        is_remote = job_data.get('job_is_remote', False)
        workplace_type = 'remote' if is_remote else None
        if not workplace_type:
            loc = job_data.get('job_location', '').lower()
            if 'remote' in loc:
                workplace_type = 'remote'
            elif 'hybrid' in loc:
                workplace_type = 'hybrid'

        return {
            "id": job_data.get('job_id', ''),
            "title": job_data.get('job_title', 'Unknown Position'),
            "company": job_data.get('employer_name', 'Unknown Company'),
            "location": job_data.get('job_location', 'Location not specified'),
            "salary": self._format_salary(job_data),
            "type": job_data.get('job_employment_type', 'Full-time'),
            "description": job_data.get('job_description', 'No description available')[:500] + '...',
            "fullDescription": job_data.get('job_description', 'No description available'),
            "source": self._get_source_name(job_data.get('job_publisher', '')),
            "sourceUrl": job_data.get('job_apply_link', '#'),
            "applyUrl": job_data.get('job_apply_link', '#'),
            "postedDate": job_data.get('job_posted_at', 'Recently'),
            "workplaceType": workplace_type,
            "requiredSkills": required_skills,
            "matchingSkills": matching_skills[:8],
            "matchScore": clamped_skills,
            "relevanceBoost": 0,
            "atsKeywords": ats_keywords,
            "atsKeywordsMatched": ats_matched_keywords,
            "atsKeywordMatchPercentage": clamped_ats,
            "interviewProbability": clamped_interview,
            "skillsMatchPercentage": clamped_skills,
            "totalResumeSkills": total_resume_skills,
            "totalMatchedSkills": total_matched_skills,
        }

    def _format_salary(self, job_data: Dict[str, Any]) -> Optional[str]:
        """Format salary information from normalized fields."""
        min_salary = job_data.get('job_min_salary')
        max_salary = job_data.get('job_max_salary')
        salary_period = job_data.get('job_salary_period', 'YEAR')

        if min_salary and max_salary:
            try:
                min_val = float(min_salary)
                max_val = float(max_salary)
                period_suffix = {
                    'YEAR': '/year', 'MONTH': '/month', 'HOUR': '/hour'
                }.get(salary_period, '/year')
                return f"${min_val:,.0f} - ${max_val:,.0f}{period_suffix}"
            except (ValueError, TypeError):
                return f"${min_salary} - ${max_salary}"
        elif min_salary:
            return f"From ${min_salary}/year"
        elif max_salary:
            return f"Up to ${max_salary}/year"
        return None

    def _get_source_name(self, publisher: str) -> str:
        """Map publisher to display name."""
        if not publisher:
            return 'Direct'
        source_map = {
            'LinkedIn': 'LinkedIn', 'Indeed': 'Indeed',
            'Glassdoor': 'Glassdoor', 'ZipRecruiter': 'ZipRecruiter',
            'Monster': 'Monster', 'CareerBuilder': 'CareerBuilder',
        }
        for key, name in source_map.items():
            if key.lower() in publisher.lower():
                return name
        return publisher or 'Direct'
