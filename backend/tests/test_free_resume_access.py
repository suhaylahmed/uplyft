from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db.database import get_db
from app.main import app
from app.routes.auth import get_current_user, require_user
from app.services.matcher import MatcherService
from app.services.credit_service import CreditService
from app.services.resume_parser import ResumeParser


@pytest.fixture
def signed_in_client(monkeypatch):
    user = SimpleNamespace(id="uplyft-qa", plan_expires_at=None, pack_credits_balance=0)
    previous = dict(app.dependency_overrides)
    app.dependency_overrides.update({
        get_current_user: lambda: user,
        require_user: lambda: user,
        get_db: lambda: None,
    })
    monkeypatch.setattr(
        ResumeParser, "parse",
        lambda *args: "Student\nPROJECTS\n• Wrote Postgres queries for the campus club dashboard.\n",
    )
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def upload():
    return {"resume_file": ("resume.pdf", b"synthetic example", "application/pdf")}


def test_free_access_skips_credit_reads_and_debits(signed_in_client, monkeypatch):
    monkeypatch.setattr(get_settings(), "free_access", True)

    def unexpected_charge(*args, **kwargs):
        pytest.fail("Free access must skip the credit ledger.")

    monkeypatch.setattr(CreditService, "check_balance", unexpected_charge)
    monkeypatch.setattr(CreditService, "deduct_credits", unexpected_charge)
    access = signed_in_client.get("/api/access")
    assert access.json() == {"free_access": True}
    response = signed_in_client.post(
        "/analyze/tailor-with-keywords", files=upload(),
        data={
            "job_description": "Requirements:\nPostgreSQL and Kubernetes",
            "selected_keywords": '["PostgreSQL", "Kubernetes"]',
            "keyword_evidence": '{"kubernetes":"I have not used Kubernetes."}',
        },
    )
    assert response.status_code == 200, response.text
    assert "x-credits-charged" not in response.headers
    result = response.json()["result"]
    assert "PostgreSQL" in result["tailored_resume"]
    assert "Kubernetes" not in result["tailored_resume"]
    checkout = signed_in_client.post("/api/checkout/create-session", json={"item_type": "pack", "currency": "USD"})
    assert checkout.status_code == 409


def test_restoring_paid_mode_reenables_rating_credit_gate(signed_in_client, monkeypatch):
    monkeypatch.setattr(get_settings(), "free_access", False)
    monkeypatch.setattr(CreditService, "check_balance", lambda *_: 0)
    assert signed_in_client.get("/api/access").json() == {"free_access": False}
    response = signed_in_client.post("/analyze/rate-resume", files=upload())
    assert response.status_code == 402, response.text


def test_tailor_still_matches_quoted_requirements_when_optional_ai_fails(signed_in_client, monkeypatch):
    monkeypatch.setattr(get_settings(), "free_access", True)
    monkeypatch.setattr(MatcherService, "analyze", AsyncMock(side_effect=TimeoutError))
    response = signed_in_client.post(
        "/analyze", files=upload(),
        data={"job_text": "Requirements:\nPostgreSQL and Kubernetes"},
    )
    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert result["match_score"] == 50
    assert result["matched_skills"] == ["PostgreSQL"]
    assert result["missing_skills"] == ["Kubernetes"]
    assert result["resume_rewrite"] == ""
