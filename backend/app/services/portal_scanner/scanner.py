import logging
from typing import List, Dict, Any, Optional

from sqlalchemy.orm import Session

from app.services.portal_scanner.adapters.greenhouse import GreenhouseAdapter
from app.services.portal_scanner.adapters.ashby import AshbyAdapter
from app.services.portal_scanner.adapters.lever import LeverAdapter
from app.services.portal_scanner.dedup import filter_seen_jobs
from app.services.portal_scanner.title_filter import filter_by_title

logger = logging.getLogger(__name__)

MIN_RESULTS_THRESHOLD = 5


class PortalScanner:
    """Orchestrates ATS portal scanning, filtering, dedup, and fallback."""

    ADAPTER_MAP: Dict[str, type] = {
        "GREENHOUSE": GreenhouseAdapter,
        "ASHBY": AshbyAdapter,
        "LEVER": LeverAdapter,
    }

    async def scan_companies(
        self,
        user_id: str,
        watched_companies: list,
        user_settings: Optional[Any],
        db: Session,
    ) -> List[Dict[str, Any]]:
        """Scan all watched companies, filter, dedup, and fallback if needed."""
        all_jobs: List[Dict[str, Any]] = []

        for company in watched_companies:
            ats_value = (
                company.ats_type.value
                if hasattr(company.ats_type, "value")
                else company.ats_type
            )
            adapter_cls = self.ADAPTER_MAP.get(ats_value)
            if not adapter_cls:
                continue

            adapter = adapter_cls()
            slug = company.api_endpoint or company.name.lower().replace(" ", "")
            try:
                jobs = await adapter.fetch_jobs(company.name, slug)
                for job in jobs:
                    job["company_name"] = company.name
                    job["company_id"] = company.id
                all_jobs.extend(jobs)
            except Exception as e:
                logger.warning("Scanner failed for %s: %s", company.name, e)

        # Title filtering
        positive = (
            user_settings.title_filter_positive if user_settings else None
        )
        negative = (
            user_settings.title_filter_negative if user_settings else None
        )
        filtered = filter_by_title(all_jobs, positive, negative)

        # Deduplication against scan history
        new_jobs = filter_seen_jobs(filtered, user_id, db)

        # Fallback to Active Jobs DB when results are sparse
        if len(new_jobs) < MIN_RESULTS_THRESHOLD:
            new_jobs = await self._fallback_search(new_jobs, positive)

        return new_jobs

    async def _fallback_search(
        self,
        current_jobs: List[Dict[str, Any]],
        positive_keywords: Optional[List[str]],
    ) -> List[Dict[str, Any]]:
        """Query Active Jobs DB API as fallback."""
        try:
            from app.services.job_search_api import JobSearchAPI

            api = JobSearchAPI()
            query = positive_keywords[0] if positive_keywords else "software engineer"
            result = await api.search_jobs(query=query)
            raw_jobs = result.get("data", []) if isinstance(result, dict) else []

            for job in raw_jobs[:10]:
                current_jobs.append({
                    "id": job.get("job_id", ""),
                    "title": job.get("job_title", ""),
                    "location": job.get("job_location", ""),
                    "url": job.get("job_apply_link", ""),
                    "updated_at": job.get("job_posted_at", ""),
                    "source_ats": "FALLBACK",
                    "company_name": job.get("employer_name", ""),
                    "company_id": None,
                })
        except Exception as e:
            logger.warning("Fallback job search failed: %s", e)

        return current_jobs
