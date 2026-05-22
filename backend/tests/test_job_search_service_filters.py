import sys
from types import SimpleNamespace

import pytest

from app.services.job_search_service import (
    _enrich_linkedin_descriptions,
    _extract_linkedin_job_id,
    _job_matches_country,
    _job_matches_job_type,
    _job_matches_work_mode,
    _parse_linkedin_job_detail_html,
    _run_jobspy,
)
from app.services.linkedin_playwright_adapter import LinkedInPlaywrightAdapter


class _FakeDataFrame:
    empty = False

    def iterrows(self):
        yield 0, {"id": "1", "title": "Engineer"}


def test_run_jobspy_passes_location_to_all_sources(monkeypatch):
    captured_kwargs = {}

    def fake_scrape_jobs(**kwargs):
        captured_kwargs.update(kwargs)
        return _FakeDataFrame()

    monkeypatch.setitem(sys.modules, "jobspy", SimpleNamespace(scrape_jobs=fake_scrape_jobs))

    rows = _run_jobspy(
        search_term="Software Engineer",
        sites=["linkedin", "indeed"],
        country_indeed="India",
        location="India",
        job_type=None,
        is_remote=None,
        results_wanted=10,
        proxies=[],
        fetch_linkedin_descriptions=True,
    )

    assert rows == [{"id": "1", "title": "Engineer"}]
    assert captured_kwargs["location"] == "India"
    assert captured_kwargs["country_indeed"] == "India"
    assert captured_kwargs["linkedin_fetch_description"] is True


def test_country_filter_rejects_linkedin_us_jobs_for_india():
    assert _job_matches_country({"location": "Bengaluru, Karnataka, India"}, "India")
    assert _job_matches_country({"location": "Remote"}, "India")
    assert not _job_matches_country({"location": "New York, United States"}, "India")


def test_work_mode_filter_uses_normalized_and_text_signals():
    assert _job_matches_work_mode({"work_mode": "Remote", "description": ""}, "remote")
    assert not _job_matches_work_mode({"work_mode": "Remote", "description": ""}, "onsite")
    assert _job_matches_work_mode({"location": "Bengaluru", "description": "Hybrid role"}, "hybrid")
    assert _job_matches_work_mode({"location": "Bengaluru", "description": ""}, "onsite")


def test_job_type_filter_keeps_fulltime_when_unspecified_but_rejects_internships():
    assert _job_matches_job_type({"title": "Software Engineer", "job_type": ""}, "fulltime")
    assert not _job_matches_job_type({"title": "Software Engineering Intern"}, "fulltime")
    assert _job_matches_job_type({"title": "Software Engineering Intern"}, "internship")
    assert _job_matches_job_type({"title": "Part-time Analyst"}, "parttime")


def test_linkedin_fallback_url_includes_country_job_type_and_work_mode():
    url = LinkedInPlaywrightAdapter._build_search_url(
        keywords="Software Engineer",
        location="India",
        job_type="internship",
        work_mode="hybrid",
    )

    assert "keywords=Software+Engineer" in url
    assert "location=India" in url
    assert "f_JT=I" in url
    assert "f_WT=3" in url


def test_linkedin_job_id_extraction_supports_common_url_shapes():
    assert _extract_linkedin_job_id({"job_url": "https://www.linkedin.com/jobs/view/4211116246"}) == "4211116246"
    assert _extract_linkedin_job_id({"job_url": "https://www.linkedin.com/jobs/search/?currentJobId=4211116246"}) == "4211116246"
    assert _extract_linkedin_job_id({"job_url": "https://www.linkedin.com/jobs/view/software-engineer-4211116246/"}) == "4211116246"
    assert _extract_linkedin_job_id({"id": "li_4211116246"}) == "4211116246"


def test_parse_linkedin_detail_html_extracts_description_and_type():
    detail = _parse_linkedin_job_detail_html(
        """
        <html>
            <h1 class="top-card-layout__title">Software Engineer</h1>
            <a class="topcard__org-name-link">ExampleCo</a>
            <span class="topcard__flavor--bullet">Bengaluru, Karnataka, India</span>
            <time datetime="2026-05-20"></time>
            <div class="show-more-less-html__markup">
                Build APIs<br>Work with Python
            </div>
            <li class="description__job-criteria-item">
                <h3>Employment type</h3>
                <span>Full-time</span>
            </li>
        </html>
        """
    )

    assert detail["title"] == "Software Engineer"
    assert detail["company"] == "ExampleCo"
    assert detail["location"] == "Bengaluru, Karnataka, India"
    assert detail["date_posted"] == "2026-05-20"
    assert detail["job_type"] == "Full-time"
    assert "Build APIs" in detail["description"]


@pytest.mark.asyncio
async def test_linkedin_http_enrichment_fills_missing_description(monkeypatch):
    class FakeResponse:
        status_code = 200
        text = """
        <div class="show-more-less-html__markup">Detailed LinkedIn description</div>
        <li class="description__job-criteria-item">
            <h3>Employment type</h3>
            <span>Internship</span>
        </li>
        """

    class FakeAsyncClient:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url):
            assert url.endswith("/4211116246")
            return FakeResponse()

    monkeypatch.setattr("app.services.job_search_service.httpx.AsyncClient", FakeAsyncClient)

    rows = [{
        "id": "li_4211116246",
        "site": "linkedin",
        "job_url": "https://www.linkedin.com/jobs/view/4211116246",
        "description": "",
    }]

    enriched = await _enrich_linkedin_descriptions(rows)

    assert enriched == 1
    assert rows[0]["description"] == "Detailed LinkedIn description"
    assert rows[0]["job_type"] == "Internship"
