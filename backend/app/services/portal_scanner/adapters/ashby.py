import logging
from typing import List, Dict, Any

import httpx

from app.services.portal_scanner.adapters.base import BaseATSAdapter

logger = logging.getLogger(__name__)

ASHBY_QUERY = (
    "query ApiJobBoardWithTeams($organizationHostedJobsPageName: String!) {"
    " jobBoard: jobBoardWithTeams(organizationHostedJobsPageName: $organizationHostedJobsPageName) {"
    " teams { ... on JobBoardTeam { name jobs { id title locationName employmentType } } } } }"
)


class AshbyAdapter(BaseATSAdapter):
    """Adapter for the Ashby public job board API."""

    API_URL = "https://jobs.ashbyhq.com/api/non-user-graphql"

    async def fetch_jobs(self, company_name: str, api_endpoint: str) -> List[Dict[str, Any]]:
        company_slug = api_endpoint or company_name.lower().replace(" ", "")
        payload = {
            "operationName": "ApiJobBoardWithTeams",
            "variables": {"organizationHostedJobsPageName": company_slug},
            "query": ASHBY_QUERY,
        }

        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(self.API_URL, json=payload)
            response.raise_for_status()
            data = response.json()

        jobs = []
        job_board = (data.get("data") or {}).get("jobBoard") or {}
        for team in job_board.get("teams", []):
            for item in team.get("jobs", []):
                job_id = item.get("id", "")
                jobs.append({
                    "id": str(job_id),
                    "title": item.get("title", ""),
                    "location": item.get("locationName", ""),
                    "url": f"https://jobs.ashbyhq.com/{company_slug}/{job_id}",
                    "updated_at": "",
                    "source_ats": "ASHBY",
                })
        return jobs
