import hashlib
from typing import List, Dict

from sqlalchemy.orm import Session

from app.db import models


def compute_url_hash(url: str) -> str:
    """Compute SHA-256 hash of a URL for deduplication."""
    return hashlib.sha256(url.encode()).hexdigest()


def filter_seen_jobs(jobs: List[Dict], user_id: str, db: Session) -> List[Dict]:
    """Remove jobs already seen by user (exist in scan_history)."""
    existing = {
        row[0]
        for row in db.query(models.ScanHistory.url_hash)
        .filter(models.ScanHistory.user_id == user_id)
        .all()
    }

    new_jobs = []
    for job in jobs:
        url_hash = compute_url_hash(job.get("url", ""))
        if url_hash not in existing:
            job["url_hash"] = url_hash
            new_jobs.append(job)
    return new_jobs
