from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseATSAdapter(ABC):
    """Abstract base class for ATS API adapters."""

    @abstractmethod
    async def fetch_jobs(self, company_name: str, api_endpoint: str) -> List[Dict[str, Any]]:
        """Fetch job listings from the ATS.

        Returns list of dicts with keys:
            id, title, location, url, updated_at, source_ats
        """
        pass
