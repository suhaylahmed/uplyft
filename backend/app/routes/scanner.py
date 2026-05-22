"""Scanner trigger, company management, and seed routes."""

import hashlib
import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import models
from app.routes.auth import get_current_user
from app.schemas.scanner import CompanyCreate, CompanyResponse, ScanResult
from app.services.portal_scanner.scanner import PortalScanner

logger = logging.getLogger(__name__)
router = APIRouter()

scanner = PortalScanner()

DEFAULT_COMPANIES = [
    {"name": "Anthropic", "careers_url": "https://www.anthropic.com/careers", "ats_type": "ASHBY", "api_endpoint": "anthropic"},
    {"name": "OpenAI", "careers_url": "https://openai.com/careers", "ats_type": "ASHBY", "api_endpoint": "openai"},
    {"name": "Stripe", "careers_url": "https://stripe.com/jobs", "ats_type": "GREENHOUSE", "api_endpoint": "stripe"},
    {"name": "Figma", "careers_url": "https://figma.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "figma"},
    {"name": "Vercel", "careers_url": "https://vercel.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "vercel"},
    {"name": "Notion", "careers_url": "https://notion.so/careers", "ats_type": "GREENHOUSE", "api_endpoint": "notion"},
    {"name": "Linear", "careers_url": "https://linear.app/careers", "ats_type": "ASHBY", "api_endpoint": "linear"},
    {"name": "Ramp", "careers_url": "https://ramp.com/careers", "ats_type": "ASHBY", "api_endpoint": "ramp"},
    {"name": "Brex", "careers_url": "https://brex.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "brex"},
    {"name": "Datadog", "careers_url": "https://www.datadoghq.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "datadog"},
    {"name": "Cloudflare", "careers_url": "https://cloudflare.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "cloudflare"},
    {"name": "Coinbase", "careers_url": "https://coinbase.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "coinbase"},
    {"name": "Rippling", "careers_url": "https://rippling.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "rippling"},
    {"name": "Scale AI", "careers_url": "https://scale.com/careers", "ats_type": "LEVER", "api_endpoint": "scaleai"},
    {"name": "Anduril", "careers_url": "https://anduril.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "andurilindustries"},
    {"name": "Palantir", "careers_url": "https://palantir.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "palantirtechnologies"},
    {"name": "Databricks", "careers_url": "https://databricks.com/careers", "ats_type": "GREENHOUSE", "api_endpoint": "databricks"},
    {"name": "Mistral AI", "careers_url": "https://mistral.ai/careers", "ats_type": "ASHBY", "api_endpoint": "mistralai"},
    {"name": "Cohere", "careers_url": "https://cohere.com/careers", "ats_type": "LEVER", "api_endpoint": "cohere"},
    {"name": "Perplexity", "careers_url": "https://perplexity.ai/careers", "ats_type": "ASHBY", "api_endpoint": "perplexity"},
]


def require_user(
    user: Optional[models.User] = Depends(get_current_user),
) -> models.User:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def seed_default_companies(db: Session) -> int:
    """Seed default companies if they don't already exist. Returns count of inserted."""
    existing = {c.name for c in db.query(models.TrackedCompany.name).all()}
    added = 0
    for entry in DEFAULT_COMPANIES:
        if entry["name"] not in existing:
            company = models.TrackedCompany(
                id=str(uuid.uuid4()),
                name=entry["name"],
                careers_url=entry["careers_url"],
                ats_type=entry["ats_type"],
                api_endpoint=entry["api_endpoint"],
                is_default=True,
            )
            db.add(company)
            added += 1
    if added:
        db.commit()
    return added


# ── Company endpoints ──────────────────────────────────────────────────────────


@router.get("/companies", response_model=list[CompanyResponse])
def list_companies(
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """List all tracked companies, annotating which the user watches."""
    companies = db.query(models.TrackedCompany).order_by(models.TrackedCompany.name).all()
    watched_ids = {c.id for c in user.watched_companies}
    results = []
    for c in companies:
        resp = CompanyResponse(
            id=c.id,
            name=c.name,
            careers_url=c.careers_url,
            ats_type=c.ats_type.value if hasattr(c.ats_type, "value") else str(c.ats_type),
            api_endpoint=c.api_endpoint,
            is_default=c.is_default,
            is_watched=c.id in watched_ids,
        )
        results.append(resp)
    return results


@router.post("/companies", response_model=CompanyResponse, status_code=201)
def add_company(
    body: CompanyCreate,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Add a new tracked company."""
    existing = db.query(models.TrackedCompany).filter(models.TrackedCompany.name == body.name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Company already exists")
    company = models.TrackedCompany(
        id=str(uuid.uuid4()),
        name=body.name,
        careers_url=body.careers_url,
        ats_type=body.ats_type,
        api_endpoint=body.api_endpoint,
        is_default=False,
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return _company_response(company)


@router.post("/companies/{company_id}/watch")
def watch_company(
    company_id: str,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Add a company to the user's watchlist."""
    company = db.query(models.TrackedCompany).filter(models.TrackedCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    if company not in user.watched_companies:
        user.watched_companies.append(company)
        db.commit()
    return {"ok": True}


@router.delete("/companies/{company_id}/watch")
def unwatch_company(
    company_id: str,
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Remove a company from the user's watchlist."""
    company = db.query(models.TrackedCompany).filter(models.TrackedCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    if company in user.watched_companies:
        user.watched_companies.remove(company)
        db.commit()
    return {"ok": True}


# ── Scan endpoints ─────────────────────────────────────────────────────────────


@router.post("/scan", response_model=ScanResult)
async def trigger_scan(
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """Trigger a scan for the user's watched companies."""
    if not user.watched_companies:
        return ScanResult(total_found=0, new_jobs=0, jobs=[])

    user_settings = (
        db.query(models.UserSettings)
        .filter(models.UserSettings.user_id == user.id)
        .first()
    )

    jobs = await scanner.scan_companies(
        user_id=user.id,
        watched_companies=user.watched_companies,
        user_settings=user_settings,
        db=db,
    )

    new_jobs = []
    for job in jobs:
        url_hash = hashlib.sha256(job.get("url", job.get("title", "")).encode()).hexdigest()
        exists = (
            db.query(models.ScanHistory)
            .filter(
                models.ScanHistory.user_id == user.id,
                models.ScanHistory.url_hash == url_hash,
            )
            .first()
        )
        if exists:
            continue

        # Record in scan history
        history = models.ScanHistory(
            id=str(uuid.uuid4()),
            user_id=user.id,
            company_id=job.get("company_id", ""),
            url_hash=url_hash,
            job_title=job.get("title", "Unknown"),
        )
        db.add(history)

        # Add to pipeline
        pipeline_item = models.PipelineItem(
            user_id=user.id,
            url=job.get("url"),
            company_name=job.get("company_name"),
            role_title=job.get("title"),
            source="scanner",
        )
        db.add(pipeline_item)
        new_jobs.append(job)

    if new_jobs:
        db.commit()

    return ScanResult(total_found=len(jobs), new_jobs=len(new_jobs), jobs=new_jobs)


@router.get("/history")
def list_scan_history(
    user: models.User = Depends(require_user),
    db: Session = Depends(get_db),
):
    """List user's scan history."""
    records = (
        db.query(models.ScanHistory)
        .filter(models.ScanHistory.user_id == user.id)
        .order_by(models.ScanHistory.scanned_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "company_id": r.company_id,
            "url_hash": r.url_hash,
            "job_title": r.job_title,
            "scanned_at": r.scanned_at.isoformat() if r.scanned_at else None,
        }
        for r in records
    ]


# ── Seed endpoint ──────────────────────────────────────────────────────────────


@router.post("/seed")
def seed_companies(db: Session = Depends(get_db)):
    """Seed default companies into the database."""
    added = seed_default_companies(db)
    return {"seeded": added}


# ── Helpers ────────────────────────────────────────────────────────────────────


def _company_response(c: models.TrackedCompany) -> CompanyResponse:
    return CompanyResponse(
        id=c.id,
        name=c.name,
        careers_url=c.careers_url,
        ats_type=c.ats_type.value if hasattr(c.ats_type, "value") else str(c.ats_type),
        api_endpoint=c.api_endpoint,
        is_default=c.is_default,
    )
