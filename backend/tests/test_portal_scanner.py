"""Tests for the portal scanner service."""

import hashlib
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.services.portal_scanner.adapters.greenhouse import GreenhouseAdapter
from app.services.portal_scanner.adapters.ashby import AshbyAdapter
from app.services.portal_scanner.adapters.lever import LeverAdapter
from app.services.portal_scanner.dedup import compute_url_hash, filter_seen_jobs
from app.services.portal_scanner.title_filter import filter_by_title
from app.services.portal_scanner.scanner import PortalScanner


# ---------------------------------------------------------------------------
# Adapter tests
# ---------------------------------------------------------------------------

GREENHOUSE_RESPONSE = {
    "jobs": [
        {
            "id": 101,
            "title": "Senior Backend Engineer",
            "location": {"name": "San Francisco, CA"},
            "absolute_url": "https://boards.greenhouse.io/acme/jobs/101",
            "updated_at": "2024-01-15T10:00:00Z",
        },
        {
            "id": 102,
            "title": "Frontend Developer",
            "location": {"name": "Remote"},
            "absolute_url": "https://boards.greenhouse.io/acme/jobs/102",
            "updated_at": "2024-01-14T08:00:00Z",
        },
    ]
}

ASHBY_RESPONSE = {
    "data": {
        "jobBoard": {
            "teams": [
                {
                    "name": "Engineering",
                    "jobs": [
                        {
                            "id": "abc-123",
                            "title": "Staff Platform Engineer",
                            "locationName": "New York, NY",
                            "employmentType": "FullTime",
                        }
                    ],
                }
            ]
        }
    }
}

LEVER_RESPONSE = [
    {
        "id": "lev-001",
        "text": "Principal Data Scientist",
        "categories": {"location": "London, UK"},
        "hostedUrl": "https://jobs.lever.co/acme/lev-001",
        "createdAt": 1705300000000,
    },
    {
        "id": "lev-002",
        "text": "Junior QA Intern",
        "categories": {"location": "Remote"},
        "hostedUrl": "https://jobs.lever.co/acme/lev-002",
        "createdAt": 1705200000000,
    },
]


def _mock_response(json_data, status_code=200):
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data
    resp.raise_for_status = MagicMock()
    return resp


@pytest.mark.asyncio
async def test_greenhouse_adapter():
    adapter = GreenhouseAdapter()
    mock_client = AsyncMock()
    mock_client.get.return_value = _mock_response(GREENHOUSE_RESPONSE)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.services.portal_scanner.adapters.greenhouse.httpx.AsyncClient", return_value=mock_client):
        jobs = await adapter.fetch_jobs("Acme", "acme")

    assert len(jobs) == 2
    assert jobs[0]["title"] == "Senior Backend Engineer"
    assert jobs[0]["source_ats"] == "GREENHOUSE"
    assert jobs[0]["location"] == "San Francisco, CA"
    assert "101" in jobs[0]["url"]


@pytest.mark.asyncio
async def test_ashby_adapter():
    adapter = AshbyAdapter()
    mock_client = AsyncMock()
    mock_client.post.return_value = _mock_response(ASHBY_RESPONSE)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.services.portal_scanner.adapters.ashby.httpx.AsyncClient", return_value=mock_client):
        jobs = await adapter.fetch_jobs("Acme", "acme")

    assert len(jobs) == 1
    assert jobs[0]["title"] == "Staff Platform Engineer"
    assert jobs[0]["source_ats"] == "ASHBY"
    assert "acme/abc-123" in jobs[0]["url"]


@pytest.mark.asyncio
async def test_lever_adapter():
    adapter = LeverAdapter()
    mock_client = AsyncMock()
    mock_client.get.return_value = _mock_response(LEVER_RESPONSE)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.services.portal_scanner.adapters.lever.httpx.AsyncClient", return_value=mock_client):
        jobs = await adapter.fetch_jobs("Acme", "acme")

    assert len(jobs) == 2
    assert jobs[0]["title"] == "Principal Data Scientist"
    assert jobs[0]["source_ats"] == "LEVER"
    assert jobs[1]["location"] == "Remote"


# ---------------------------------------------------------------------------
# Dedup tests
# ---------------------------------------------------------------------------

def test_compute_url_hash():
    url = "https://example.com/job/1"
    expected = hashlib.sha256(url.encode()).hexdigest()
    assert compute_url_hash(url) == expected


def test_filter_seen_jobs():
    jobs = [
        {"url": "https://example.com/job/1", "title": "A"},
        {"url": "https://example.com/job/2", "title": "B"},
        {"url": "https://example.com/job/3", "title": "C"},
    ]
    seen_hash = compute_url_hash("https://example.com/job/2")

    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_db.query.return_value = mock_query
    mock_query.filter.return_value = mock_query
    mock_query.all.return_value = [(seen_hash,)]

    with patch("app.services.portal_scanner.dedup.models") as mock_models:
        mock_models.ScanHistory = MagicMock()
        mock_models.ScanHistory.url_hash = "url_hash"
        mock_models.ScanHistory.user_id = "user_id"
        result = filter_seen_jobs(jobs, "user-1", mock_db)

    assert len(result) == 2
    titles = [j["title"] for j in result]
    assert "B" not in titles
    assert all("url_hash" in j for j in result)


# ---------------------------------------------------------------------------
# Title filter tests
# ---------------------------------------------------------------------------

def test_filter_by_title_positive():
    jobs = [
        {"title": "Senior Backend Engineer"},
        {"title": "Frontend Developer"},
        {"title": "Staff Platform Engineer"},
    ]
    result = filter_by_title(jobs, positive_keywords=["Senior", "Staff"])
    assert len(result) == 2
    assert result[0]["title"] in ("Senior Backend Engineer", "Staff Platform Engineer")


def test_filter_by_title_negative():
    jobs = [
        {"title": "Senior Backend Engineer"},
        {"title": "Junior QA Intern"},
        {"title": "Lead DevOps Engineer"},
    ]
    result = filter_by_title(jobs, negative_keywords=["Junior", "Intern"])
    assert len(result) == 2
    titles = [j["title"] for j in result]
    assert "Junior QA Intern" not in titles


def test_filter_by_title_seniority_boost():
    jobs = [
        {"title": "Software Engineer"},
        {"title": "Senior Software Engineer"},
        {"title": "Staff Software Engineer"},
    ]
    result = filter_by_title(jobs)
    assert result[0]["title"] == "Staff Software Engineer"
    assert result[1]["title"] == "Senior Software Engineer"


def test_filter_by_title_both_keywords():
    jobs = [
        {"title": "Senior Backend Engineer"},
        {"title": "Junior QA Intern"},
        {"title": "Staff Frontend Developer"},
        {"title": "Lead Platform Engineer"},
    ]
    result = filter_by_title(
        jobs,
        positive_keywords=["Engineer", "Developer"],
        negative_keywords=["Junior", "Intern"],
    )
    assert len(result) == 3
    assert all("Junior" not in j["title"] for j in result)


# ---------------------------------------------------------------------------
# Scanner orchestration test
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_scanner_orchestration():
    """Test full scan flow with mocked adapters and no fallback needed."""
    company = SimpleNamespace(
        id="c-1",
        name="Acme",
        ats_type=SimpleNamespace(value="GREENHOUSE"),
        api_endpoint="acme",
    )
    settings = SimpleNamespace(
        title_filter_positive=["Engineer"],
        title_filter_negative=["Intern"],
    )

    fake_jobs = [
        {"id": str(i), "title": f"Engineer {i}", "location": "Remote", "url": f"https://ex.com/{i}", "updated_at": "", "source_ats": "GREENHOUSE"}
        for i in range(6)
    ]

    mock_adapter = AsyncMock()
    mock_adapter.fetch_jobs.return_value = fake_jobs

    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_db.query.return_value = mock_query
    mock_query.filter.return_value = mock_query
    mock_query.all.return_value = []

    scanner = PortalScanner()

    with patch.dict(scanner.ADAPTER_MAP, {"GREENHOUSE": lambda: mock_adapter}), \
         patch("app.services.portal_scanner.dedup.models") as mock_models:
        mock_models.ScanHistory = MagicMock()
        mock_models.ScanHistory.url_hash = "url_hash"
        mock_models.ScanHistory.user_id = "user_id"
        result = await scanner.scan_companies("user-1", [company], settings, mock_db)

    assert len(result) == 6
    assert all(j.get("company_name") == "Acme" for j in result)


@pytest.mark.asyncio
async def test_scanner_fallback_triggered():
    """When fewer than 5 results, fallback to Active Jobs DB is invoked."""
    company = SimpleNamespace(
        id="c-1",
        name="TinyOrg",
        ats_type=SimpleNamespace(value="LEVER"),
        api_endpoint="tinyorg",
    )
    settings = SimpleNamespace(
        title_filter_positive=None,
        title_filter_negative=None,
    )

    mock_adapter = AsyncMock()
    mock_adapter.fetch_jobs.return_value = [
        {"id": "1", "title": "Dev", "location": "NYC", "url": "https://ex.com/1", "updated_at": "", "source_ats": "LEVER"},
    ]

    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_db.query.return_value = mock_query
    mock_query.filter.return_value = mock_query
    mock_query.all.return_value = []

    fallback_data = {
        "data": [
            {"job_id": f"fb-{i}", "job_title": f"Fallback Job {i}", "job_location": "Remote", "job_apply_link": f"https://fb.com/{i}", "job_posted_at": "", "employer_name": "FallbackCo"}
            for i in range(3)
        ]
    }

    scanner = PortalScanner()

    with patch.dict(scanner.ADAPTER_MAP, {"LEVER": lambda: mock_adapter}), \
         patch("app.services.portal_scanner.dedup.models") as mock_models, \
         patch("app.services.job_search_api.JobSearchAPI") as MockAPI:
        mock_models.ScanHistory = MagicMock()
        mock_models.ScanHistory.url_hash = "url_hash"
        mock_models.ScanHistory.user_id = "user_id"
        api_instance = AsyncMock()
        api_instance.search_jobs.return_value = fallback_data
        MockAPI.return_value = api_instance
        result = await scanner.scan_companies("user-1", [company], settings, mock_db)

    assert len(result) == 4  # 1 original + 3 fallback
    assert any(j.get("source_ats") == "FALLBACK" for j in result)
