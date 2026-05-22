import logging
from typing import List, Dict, Any

import httpx

from app.services.portal_scanner.adapters.base import BaseATSAdapter

logger = logging.getLogger(__name__)


class GreenhouseAdapter(BaseATSAdapter):
    """Adapter for the Greenhouse public job board API."""

    BASE_URL = "https://boards-api.greenhouse.io/v1/boards"

    async def fetch_jobs(self, company_name: str, api_endpoint: str) -> List[Dict[str, Any]]:
        board_token = api_endpoint or company_name.lower().replace(" ", "")
        url = f"{self.BASE_URL}/{board_token}/jobs"

        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()

        jobs = []
        for item in data.get("jobs", []):
            location = item.get("location", {})
            location_name = location.get("name", "") if isinstance(location, dict) else ""
            jobs.append({
                "id": str(item.get("id", "")),
                "title": item.get("title", ""),
                "location": location_name,
                "url": item.get("absolute_url", ""),
                "updated_at": item.get("updated_at", ""),
                "source_ats": "GREENHOUSE",
            })
        return jobs
