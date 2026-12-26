from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.database import get_db
from app.db.models import ResumeBuilder
from app.routes.auth import get_current_user
from app.routes.resume_builder import ResumeData, render_resume_html, router
from app.services import text_resume_parser


RESUME_TEXT = """Morgan Sample
morgan@example.test | 212-555-0100 | Portland, OR

SUMMARY
Built reporting tools for nonprofits.

EXPERIENCE
Data Analyst | Example Systems
2021 - Present
- Automated reporting for six teams.

EDUCATION
Example University
B.S. Statistics
2021
GPA: 3.8/4.0

SKILLS: Python, SQL

PROJECTS
Metrics Dashboard
- Displayed usage patterns.

CERTIFICATIONS
Data Practitioner | Example Institute | 2024
Credential ID: EX-123

AWARDS AND HONORS: Community Impact Prize

SELECTED PUBLICATIONS
Publications infrastructure for small teams
https://example.test/work

VOLUNTEER EXPERIENCE
Food bank data projects
- Trained volunteers.
"""


@pytest.fixture
def builder_client(monkeypatch):
    monkeypatch.setattr(text_resume_parser, "LLM_FALLBACK_ENABLED", False)
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    ResumeBuilder.__table__.create(engine)

    def database():
        with Session(engine) as session:
            yield session

    app = FastAPI()
    app.include_router(router, prefix="/resume-builder")
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id="resume-builder-test")
    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        yield client
    engine.dispose()


def test_import_edit_save_and_render_recognized_sections(builder_client):
    client = builder_client
    imported = client.post("/resume-builder/parse-text", json={"raw_text": RESUME_TEXT, "source": "enhanced"})
    assert imported.status_code == 200, imported.text
    assert imported.json()["persisted"] is True
    resume = imported.json()["resume"]
    assert resume["contact"]["name"] == "Morgan Sample"
    assert resume["summary"] == "Built reporting tools for nonprofits."
    assert resume["experience"][0]["bullets"] == ["Automated reporting for six teams."]
    assert resume["education"][0]["dates"] == "2021"
    assert resume["education"][0]["gpa"] == "3.8/4.0"
    assert resume["projects"][0]["name"] == "Metrics Dashboard"
    assert resume["skills"][0]["items"] == ["Python", "SQL"]
    assert resume["certifications"] == [{
        "name": "Data Practitioner", "issuer": "Example Institute", "date": "2024", "credential_id": "EX-123",
    }]
    assert resume["awards"] == "Community Impact Prize"
    assert resume["publications"] == "Publications infrastructure for small teams\nhttps://example.test/work"
    assert resume["volunteer"] == "Food bank data projects\n- Trained volunteers."

    resume["certifications"][0]["credential_id"] = "EX-456"
    resume["awards"] = "Community Leadership Prize"
    resume["publications"] = "Report <revised>\nSecond citation"
    resume["volunteer"] = "Coordinated a food bank training program."
    saved = client.put("/resume-builder/resume", json={"resume_json": resume, "selected_template_id": "mit_style"})
    assert saved.status_code == 200, saved.text
    assert client.get("/resume-builder/state").json() == {"resume_json": resume, "selected_template_id": "mit_style"}

    for template_id in ("ats_classic", "mit_style", "stanford_style"):
        html = render_resume_html(ResumeData.model_validate(resume), template_id)
        for text in ("EX-456", "Community Leadership Prize", "Report &lt;revised&gt;\nSecond citation", resume["volunteer"]):
            assert text in html


def test_legacy_draft_can_be_saved_without_new_fields(builder_client):
    legacy = {"contact": {"name": "Morgan Sample"}, "skills": [{"category": "Data", "items": ["SQL"]}]}
    assert builder_client.put("/resume-builder/state", json={"resume_json": legacy}).status_code == 200
    resume = builder_client.get("/resume-builder/resume").json()["resume_json"]
    assert resume["contact"]["name"] == "Morgan Sample"
    assert resume["skills"] == legacy["skills"]
    assert resume["certifications"] == []
    assert all(resume[key] == "" for key in ("awards", "publications", "volunteer"))


def test_fallback_keeps_optional_sections_found_by_deterministic_parser(monkeypatch):
    monkeypatch.setattr(text_resume_parser, "LLM_FALLBACK_ENABLED", True)
    monkeypatch.setattr(text_resume_parser, "CONFIDENCE_THRESHOLD", 1.0)
    parser = text_resume_parser.TextResumeParser()
    model_resume = parser._extract_structured(RESUME_TEXT)
    model_resume["contact"]["linkedin"] = "linkedin.com/in/morgan-sample"
    model_resume.pop("certifications")
    model_resume.pop("awards")
    model_resume.pop("publications")
    model_resume["volunteer"] = "Trained volunteers."
    monkeypatch.setattr(parser, "_llm_fallback", lambda _: model_resume)

    result = parser.parse(RESUME_TEXT, "enhanced")
    assert any("fallback used" in warning for warning in result["warnings"])
    assert result["resume"]["certifications"][0]["credential_id"] == "EX-123"
    assert result["resume"]["awards"] == "Community Impact Prize"
    assert result["resume"]["publications"].endswith("https://example.test/work")
    assert result["resume"]["volunteer"] == "Food bank data projects\n- Trained volunteers."
