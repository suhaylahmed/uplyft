"""Tailor to JD, from the uploaded file to the exported PDF. The model is always faked here."""
import asyncio
import io
import json

import fitz
import pytest
from docx import Document

from app.services.matcher import MatcherService
from app.services.openai_client import OpenAIClient
from app.services.pdf_generator import PDFGenerator
from app.services.resume_evidence import (
    adds_unsupported_claim, apply_edits, job_requirements, keyword_edits, reflow_wrapped_lines,
    review_tailored_edits, tailor_edits, tailoring_candidates,
)
from app.services.resume_parser import (
    ResumeParser, _detect_column_boundary, _extract_lines_from_words,
)
from test_free_resume_access import signed_in_client, upload  # noqa: F401

POSTING = "Backend Engineer\nRequirements:\nPostgreSQL and Kubernetes\nReport results to stakeholders"
RESUME = (
    "Sam Example\nsam@example.com | 555-010-0100\n\nSUMMARY\n"
    "Engineer with four years of experience building internal tools for retail teams.\n\n"
    "EXPERIENCE\nEngineer, Acme 06/2021 - 08/2025\n"
    "- Wrote Postgres queries to summarize weekly attendance for 12 clubs.\n"
    "- Helped the sales team by putting together a monthly report.\n\n"
    "EDUCATION\nBachelor of Science in Computer Science from the University of Somewhere, with honors\n\n"
    "SKILLS\nPython, SQL, Git, Docker, Postgres, React, JavaScript, Figma, Excel"
)
SQL_LINE, REPORT_LINE = 8, 9


def fake_model(monkeypatch, *rewrites, supported=None):
    """Answer rewrite prompts in order, and approve every pair unless told otherwise."""
    prompts, queue = [], list(rewrites)

    async def generate(self, prompt, **kwargs):
        prompts.append(prompt)
        if prompt.startswith("You check resume edits"):
            pairs = json.loads(prompt[prompt.index("[{"):])
            return {"supported": supported if supported is not None else [pair["id"] for pair in pairs]}
        return {"edits": queue.pop(0) if queue else []}

    monkeypatch.setattr(OpenAIClient, "generate", generate)
    return prompts


# ── Reading the file ─────────────────────────────────────────────────────────

def word(text, x0, top, width=None):
    return {"text": text, "x0": x0, "x1": x0 + (width or 6 * len(text)), "top": top}


def test_bullet_glyph_off_the_baseline_stays_at_the_start():
    words = [word("Built", 60, 100), word("tools", 95, 100), word("(cid:127)", 45, 101.5, 5)]
    assert _extract_lines_from_words(words) == ["- Built tools"]


def test_short_single_column_page_is_not_split_into_columns():
    words = []
    for row in range(12):
        length = 14 if row in (3, 7) else 7  # Only two lines reach the right of the page.
        words += [word("word", 50 + 35 * i, 100 + 15 * row, 30) for i in range(length)]
    assert _detect_column_boundary(words, 612) is None


def test_two_column_page_is_still_split():
    words = []
    for row in range(12):
        words += [word("left", 50 + 35 * i, 100 + 15 * row, 30) for i in range(5)]
        words += [word("right", 330 + 35 * i, 100 + 15 * row, 30) for i in range(6)]
    assert 220 < _detect_column_boundary(words, 612) <= 330


def test_word_bullets_and_dates_survive_parsing():
    document = Document()
    document.add_paragraph("Sam Example")
    document.add_heading("Experience", 1)
    document.add_paragraph("Engineer, Acme 06/2021 - 08/2025")
    document.add_paragraph("Wrote Postgres queries for the attendance dashboard.", style="List Bullet")
    document.add_paragraph("PROJECTS", style="List Paragraph")
    document.add_table(1, 1).cell(0, 0).add_paragraph("Built the weekly report.", style="List Bullet")
    buffer = io.BytesIO()
    document.save(buffer)
    lines = ResumeParser().parse(buffer.getvalue(), "resume.docx").split("\n")
    assert "Engineer, Acme 06/2021 - 08/2025" in lines
    assert "- Wrote Postgres queries for the attendance dashboard." in lines
    assert "- Built the weekly report." in lines
    assert "PROJECTS" in lines


@pytest.mark.parametrize("wrapped,joined", [
    ("- Moved the scripts to Docker so the team could\nrelease every week.",
     "- Moved the scripts to Docker so the team could release every week."),
    ("- Handled orders for every regional warehouse, around\n40000 per day.",
     "- Handled orders for every regional warehouse, around 40000 per day."),
    ("- Built a dashboard with React and\nPostgres for clubs.", "- Built a dashboard with React and Postgres for clubs."),
    ("- Moved scripts so the team could\n\nrelease weekly", "- Moved scripts so the team could release weekly"),
])
def test_wrapped_lines_are_joined(wrapped, joined):
    assert reflow_wrapped_lines(wrapped) == joined


@pytest.mark.parametrize("text", [
    "- Built the dashboard for clubs\nSoftware Engineer, Acme",
    "- Built the dashboard for clubs\n2019 - 2021",
    "- Built the dashboard for clubs\n06/2021 - 08/2025",
    "- Built the dashboard.\n- Wrote the docs.",
    "sam@example.com | Springfield and\nportfolio.example",
    "Python, SQL, Docker, React,\nEDUCATION",
    RESUME,
])
def test_separate_lines_stay_separate(text):
    assert reflow_wrapped_lines(text) == text


# ── Grounding ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("before,after", [
    ("- Wrote Python scripts for the team.", "- Wrote Python scripts for the team, saving 30% of the time."),
    ("- Wrote 3 Python scripts for the team.", "- Wrote 30 Python scripts for the team."),
    ("- Wrote 3 Python scripts for the team.", "- Wrote Python scripts for the team."),
    ("- Wrote Python scripts for the team.", "- Wrote Python scripts for five teams."),
    ("- Deployed the web service.", "- Deployed the web service to Kubernetes."),
    ("- Deployed the web service with Docker.", "- Deployed the web service."),
    ("- Built the billing page.", "- Built the billing page for Stripe."),
    ("- Built the billing page.", "- Built the billing page to meet HIPAA rules."),
    ("- Helped the sales team with reports.", "- Led the sales team on reports."),
    ("- Responsible for the order service.", "- Owned the order service."),
    ("- Built the order service.", "- Built a scalable order service."),
    ("- Gave medication on schedule.", "- Safely administered medication on schedule."),
])
def test_new_facts_are_rejected(before, after):
    assert adds_unsupported_claim(before, after)


@pytest.mark.parametrize("before,after", [
    ("- Wrote Postgres queries for the dashboard.", "- Queried PostgreSQL for the dashboard."),
    ("- Put together monthly reports for the sales team.", "- Reported monthly to the sales team."),
    ("- Sent the newsletter to 18,000 people, raising opens from 19% to 27%.",
     "- Raised opens from 19% to 27% on a newsletter sent to 18000 people."),
    ("- Led a team of 4 on the Acme account.", "- Led 4 people on the Acme account."),
])
def test_faithful_rewrites_are_allowed(before, after):
    assert not adds_unsupported_claim(before, after)


def test_only_sentences_about_the_work_are_offered_for_rewriting():
    candidates = tailoring_candidates(RESUME)
    assert set(candidates) == {4, SQL_LINE, REPORT_LINE}


def test_resume_without_bullets_or_uppercase_headings_can_be_tailored():
    resume = ("Sam Example\nEducation\nStudied computer science at the university for three years in total\n"
              "Work Experience\nPut together monthly reports for the sales team about their campaigns")
    assert set(tailoring_candidates(resume)) == {4}


def test_punctuation_only_and_malformed_edits_are_dropped():
    candidates = {1: "- Moved the scripts so that the team could release weekly."}
    for replacement in ("Moved the scripts, so the team could release weekly.", "", None, "<b>Moved</b> scripts"):
        response = {"edits": [{"line_index": 1, "replacement": replacement}]}
        assert review_tailored_edits(candidates, response, POSTING) == []
    for response in (None, {}, {"edits": "no"}, {"edits": [3, {"line_index": True}, {"line_index": 9}]}):
        assert review_tailored_edits(candidates, response, POSTING) == []


# ── Tailoring ────────────────────────────────────────────────────────────────

def run_tailor(resume=RESUME, selected=()):
    requirements = job_requirements(POSTING, resume)
    edits = keyword_edits(resume, requirements, list(selected), {})
    return asyncio.run(tailor_edits(resume, POSTING, requirements, edits))


def test_rewrites_use_the_posting_and_quote_it(monkeypatch):
    prompts = fake_model(monkeypatch, [
        {"line_index": REPORT_LINE, "replacement": "Reported monthly results, helping the sales team.",
         "requirement": "report results to stakeholders"},
        {"line_index": SQL_LINE, "replacement": "Summarized weekly attendance for 12 clubs with Postgres queries.",
         "requirement": "a line that is not in the posting"},
    ])
    edits = run_tailor()
    assert "PostgreSQL and Kubernetes" in prompts[0]
    assert "sam@example.com" not in prompts[0]
    assert [(edit.line_index, edit.source) for edit in edits] == [
        (SQL_LINE, "Job posting"), (REPORT_LINE, "report results to stakeholders"),
    ]
    assert "- Reported monthly results, helping the sales team." in apply_edits(RESUME, edits)


def test_rewrite_builds_on_the_keyword_edit(monkeypatch):
    fake_model(monkeypatch, [
        {"line_index": SQL_LINE, "replacement": "Summarized weekly attendance for 12 clubs with PostgreSQL queries."},
    ])
    (edit,) = run_tailor(selected=["PostgreSQL"])
    assert edit.before == RESUME.split("\n")[SQL_LINE]
    assert edit.keyword_ids == ["postgresql"]
    assert edit.after == "- Summarized weekly attendance for 12 clubs with PostgreSQL queries."
    assert edit.after in apply_edits(RESUME, [edit])


def test_rewrite_that_loses_the_posting_keyword_keeps_the_keyword_edit(monkeypatch):
    fake_model(monkeypatch, [
        {"line_index": SQL_LINE, "replacement": "Summarized weekly attendance for 12 clubs with Postgres queries."},
    ])
    (edit,) = run_tailor(selected=["PostgreSQL"])
    assert edit.after == "- Wrote PostgreSQL queries to summarize weekly attendance for 12 clubs."


def test_rejected_rewrite_gets_one_retry(monkeypatch):
    prompts = fake_model(
        monkeypatch,
        [{"line_index": REPORT_LINE, "replacement": "Led the sales team and its monthly report."}],
        [{"line_index": REPORT_LINE, "replacement": "Put together a monthly report to help the sales team."}],
    )
    (edit,) = run_tailor()
    assert edit.after == "- Put together a monthly report to help the sales team."
    assert "rejected" in prompts[1]


def test_second_check_can_veto_a_rewrite(monkeypatch):
    fake_model(monkeypatch, [
        {"line_index": REPORT_LINE, "replacement": "Put together a monthly report that grew sales."},
    ], supported=[])
    assert run_tailor() == []


def test_edits_are_not_returned_unchecked(monkeypatch):
    async def generate(self, prompt, **kwargs):
        if prompt.startswith("You check resume edits"):
            return {"response": "unclear"}
        return {"edits": [{"line_index": REPORT_LINE, "replacement": "Put together a monthly report for sales."}]}

    monkeypatch.setattr(OpenAIClient, "generate", generate)
    with pytest.raises(ValueError):
        run_tailor()


# ── Routes ───────────────────────────────────────────────────────────────────

def post_tailor(client, **data):
    form = {"job_description": POSTING, "selected_keywords": "[]", "enhancement_mode": "full", **data}
    return client.post("/analyze/tailor-with-keywords", files=upload(), data=form)


def test_full_mode_works_without_selected_keywords(signed_in_client, monkeypatch):  # noqa: F811
    fake_model(monkeypatch, [{"line_index": 2, "replacement": "Queried PostgreSQL for the campus club dashboard."}])
    response = post_tailor(signed_in_client)
    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert "- Queried PostgreSQL for the campus club dashboard." in result["tailored_resume"].replace("•", "-")
    assert result["notice"] == ""
    assert post_tailor(signed_in_client, enhancement_mode="keywords_grammar").status_code == 400


def test_failed_rewrite_is_reported_and_keeps_keyword_edits(signed_in_client, monkeypatch):  # noqa: F811
    async def fail(*args, **kwargs):
        raise TimeoutError

    monkeypatch.setattr(OpenAIClient, "generate", fail)
    result = post_tailor(signed_in_client, selected_keywords='["PostgreSQL"]').json()["result"]
    assert "temporarily unavailable" in result["notice"]
    assert len(result["edits"]) == 1 and "PostgreSQL" in result["tailored_resume"]


def test_full_mode_uses_the_posting_name_for_supported_skills(signed_in_client, monkeypatch):  # noqa: F811
    fake_model(monkeypatch)
    result = post_tailor(signed_in_client).json()["result"]
    assert "PostgreSQL" in result["tailored_resume"] and "Kubernetes" not in result["tailored_resume"]
    assert result["keywords_skipped"] == []


def test_every_offered_keyword_can_be_used(signed_in_client, monkeypatch):  # noqa: F811
    posting = "Ward nurse\nWound dressing and patient care are part of every shift."

    async def generate(self, prompt, **kwargs):
        return {"match_score": 50, "matched_skills": ["Nursing"], "gap_analysis": {},
                "missing_skills": ["wound dressing", "a skill the posting never names"]}

    monkeypatch.setattr(OpenAIClient, "generate", generate)
    body = signed_in_client.post("/analyze", files=upload(), data={"job_text": posting}).json()
    offered = {word for group in body["keyword_categories"] for word in group["keywords"]}
    assert offered == {"Wound dressing", "patient care"}
    assert offered == {row["keyword"] for row in body["result"]["requirements"]}
    result = post_tailor(
        signed_in_client, job_description=posting, selected_keywords='["Wound dressing"]',
        enhancement_mode="keywords_grammar",
        keyword_evidence='{"wound dressing": "Practised wound dressing on placement at a city clinic."}',
    ).json()["result"]
    assert "Practised wound dressing" in result["tailored_resume"]


@pytest.mark.parametrize("failing", ["gaps", "letter"])
def test_analysis_keeps_whichever_half_succeeds(monkeypatch, failing):
    async def generate(self, prompt, **kwargs):
        letter = "Write a cover letter" in prompt
        if letter == (failing == "letter"):
            raise TimeoutError
        if letter:
            return {"cover_letter": "Dear Hiring Team,", "interview_questions": [{"question": "Why us?"}]}
        return {"match_score": 40, "matched_skills": ["SQL"], "missing_skills": ["Kubernetes"], "gap_analysis": {}}

    monkeypatch.setattr(OpenAIClient, "generate", generate)
    result = asyncio.run(MatcherService().analyze(RESUME, POSTING))
    assert bool(result.cover_letter) == (failing == "gaps")
    assert bool(result.matched_skills) == (failing == "letter")


# ── Export ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("make", ["generate_resume_pdf", "generate_cover_letter_pdf"])
def test_pdf_export_keeps_every_word_on_the_page(make):
    bullet = "- Moved the old deployment scripts to Docker so the team could release weekly instead of monthly "
    text = "Zoë Łukasz\nEXPERIENCE\n" + "\n".join(f"{bullet * 2}number{i}" for i in range(60))
    document = fitz.open(stream=getattr(PDFGenerator(), make)(text), filetype="pdf")
    assert len(document) > 1
    exported = " ".join(page.get_text() for page in document)
    assert "Zoë Łukasz" in exported
    assert exported.count("monthly") == 120
    assert all(f"number{i}" in exported.split() for i in range(60))
    for page in document:
        assert all(block[2] <= page.rect.width - 45 and block[3] <= page.rect.height - 45
                   for block in page.get_text("blocks"))
