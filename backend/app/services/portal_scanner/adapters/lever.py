import logging
from typing import List, Dict, Any

import httpx

from app.services.portal_scanner.adapters.base import BaseATSAdapter

logger = logging.getLogger(__name__)


class LeverAdapter(BaseATSAdapter):
    """Adapter for the Lever public postings API."""

    BASE_URL = "https://api.lever.co/v0/postings"

    async def fetch_jobs(self, company_name: str, api_endpoint: str) -> List[Dict[str, Any]]:
        company_slug = api_endpoint or company_name.lower().replace(" ", "")
        url = f"{self.BASE_URL}/{company_slug}"

        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()

        if not isinstance(data, list):
            data = []

        jobs = []
        for item in data:
            categories = item.get("categories", {})
            location = categories.get("location", "") if isinstance(categories, dict) else ""
            jobs.append({
                "id": str(item.get("id", "")),
                "title": item.get("text", ""),
                "location": location,
                "url": item.get("hostedUrl", ""),
                "updated_at": str(item.get("createdAt", "")),
                "source_ats": "LEVER",
            })
        return jobs
