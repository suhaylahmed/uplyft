from typing import List, Dict, Optional

SENIORITY_WEIGHTS = {"principal": 4, "staff": 3, "lead": 2, "senior": 1}


def _seniority_score(title: str) -> int:
    """Higher score for senior-level titles (weighted)."""
    lower = title.lower()
    return sum(w for kw, w in SENIORITY_WEIGHTS.items() if kw in lower)


def filter_by_title(
    jobs: List[Dict],
    positive_keywords: Optional[List[str]] = None,
    negative_keywords: Optional[List[str]] = None,
) -> List[Dict]:
    """Filter jobs by title keywords and sort by seniority boost.

    - If positive keywords are set, only keep jobs matching at least one.
    - If negative keywords are set, exclude jobs matching any.
    - Results are sorted so senior-level roles appear first.
    """
    filtered = []
    for job in jobs:
        title = job.get("title", "").lower()

        if positive_keywords:
            if not any(kw.lower() in title for kw in positive_keywords):
                continue

        if negative_keywords:
            if any(kw.lower() in title for kw in negative_keywords):
                continue

        filtered.append(job)

    filtered.sort(key=lambda j: _seniority_score(j.get("title", "")), reverse=True)
    return filtered
