import pytest

from app.services.resume_evidence import (
    apply_edits,
    benchmark_evidence,
    find_skill_evidence,
    job_requirements,
    keyword_edits,
    requirement_score,
    review_wording_edits,
)
from app.services.skill_validator import validate_missing_skills


# One positive or negative judgement per labeled synthetic example.
EVIDENCE_CASES = [
    ("PostgreSQL", "Wrote Postgres queries for the club attendance dashboard.", True),
    ("Kubernetes", "I have not used Kubernetes.", False),
    ("Go", "I go to a weekly meeting.", False),
    ("Go", "Built a web service in Go for the engineering team.", True),
    ("C++", "Built a tool in C++ and released it.", True),
    ("C#", "Wrote a desktop client in C#.", True),
    (".NET", "Maintained internal APIs on .NET.", True),
    ("SQL", "Maintained a NoSQL database.", False),
    ("Redux", "Built a React app with shared state.", False),
    ("JavaScript", "Upgraded an existing Node.js service.", False),
    ("Docker", "I want to learn Docker for my next project.", False),
    ("Kubernetes", "Deployed services to a Kubernetes cluster.", True),
    ("Docker", "Wrote a Dockerfile for the club dashboard.", True),
    ("Excel", "Built a forecast in Microsoft Excel.", True),
]


@pytest.mark.parametrize("skill,resume,expected", EVIDENCE_CASES)
def test_resume_evidence_matches_labeled_examples(skill, resume, expected):
    assert bool(find_skill_evidence(resume, skill)) is expected


def test_regression_fixture_comparison():
    old = sum((not validate_missing_skills([skill], resume)) == expected
              for skill, resume, expected in EVIDENCE_CASES)
    new = sum(bool(find_skill_evidence(resume, skill)) == expected
              for skill, resume, expected in EVIDENCE_CASES)
    assert new == len(EVIDENCE_CASES)
    assert new > old


def test_job_requirements_keep_source_priority_and_fixed_coverage():
    posting = (
        "Requirements:\nPostgreSQL, Docker and Kubernetes\n"
        "Preferred:\nAWS and React Native\nBenefits:\nFree Slack membership"
    )
    original = "Maya\nPROJECTS\n• Wrote Postgres queries for a campus club."
    before = job_requirements(posting, original)
    assert {row.id for row in before} == {
        "postgresql", "docker", "kubernetes", "amazon web services", "react native",
    }
    assert next(row for row in before if row.id == "docker").source == "PostgreSQL, Docker and Kubernetes"
    assert next(row for row in before if row.id == "amazon web services").priority == "preferred"
    original_score = requirement_score(before)
    alias_only = keyword_edits(original, before, ["PostgreSQL"], {})
    assert "PostgreSQL" in apply_edits(original, alias_only)
    assert requirement_score(job_requirements(posting, apply_edits(original, alias_only))) == original_score

    edits = keyword_edits(
        original, before, ["PostgreSQL", "Docker", "Kubernetes", "Terraform"],
        {"docker": "Wrote a Dockerfile to package the club dashboard.", "kubernetes": "I have not used Kubernetes."},
    )
    final = apply_edits(original, edits)
    after = job_requirements(posting, final)
    assert [row.id for row in before] == [row.id for row in after]
    assert "Dockerfile" in final and "Kubernetes" not in final and "Terraform" not in final
    assert original_score == 33 and requirement_score(after) == 67


def test_benchmark_does_not_score_unrelated_or_duplicate_terms():
    items = [("Python", "High", ""), ("Postgres", "High", ""), ("PostgreSQL", "High", "")]
    rows = benchmark_evidence("Postgres\nJava\nReact\nFigma", items, "test benchmark")
    assert [row.id for row in rows] == ["python", "postgresql"]
    assert [bool(row.evidence) for row in rows] == [False, True]


@pytest.mark.parametrize("keyword,line,expected", [
    # The benchmark lists names in lowercase; the resume must not lose its capitals.
    ("spring boot", "ProjectName2|SpringBoot,Express.js,jQuery", "ProjectName2|Spring Boot,Express.js,jQuery"),
    ("mongodb", "Stored events in Mongo", "Stored events in MongoDB"),
    ("react", "ProjectName1|React.js,Angular", "ProjectName1|React,Angular"),
    # A name we have no casing for keeps the candidate's own capitals.
    ("micro services", "Built MicroServices", "Built Micro Services"),
    # Plain lowercase words may be normalized; a capitalized one is left alone.
    ("scikit-learn", "Trained models with sklearn", "Trained models with scikit-learn"),
    ("machine learning", "Python, ML, SQL", None),
    # Related tools are evidence, but swapping the name would change the fact.
    ("spring boot", "Built a service with Spring", None),
    ("agile", "Ran a Kanban board", None),
    ("scrum", "Worked in an agile team", None),
    ("rest api", "Responsible for building RESTful APIs in Python", None),
    ("angular", "Maintained an AngularJS app", None),
])
def test_keyword_edits_keep_names_and_capitals(keyword, line, expected):
    rows = benchmark_evidence(line, [(keyword, "High", "")], "test benchmark")
    assert rows[0].evidence == line
    edits = keyword_edits(line, rows, [keyword], {})
    assert [edit.after for edit in edits] == ([expected] if expected else [])


@pytest.mark.parametrize("posting,line,expected", [
    ("Scrum", "Worked in an Agile team", None),
    ("SwiftUI", "Built an app in Swift", None),
    ("Lambda", "Shipped serverless jobs", None),
    ("PostgreSQL", "Wrote Postgres queries", "Wrote PostgreSQL queries"),
])
def test_posting_terms_never_replace_a_related_skill(posting, line, expected):
    rows = job_requirements(f"Requirements:\n{posting}", line)
    assert rows[0].evidence == line
    edits = keyword_edits(line, rows, [row.id for row in rows], {})
    assert [edit.after for edit in edits] == ([expected] if expected else [])


def test_wording_review_rejects_new_metrics_tools_and_credentials():
    original = {2: "• Built tests for the API.", 5: "• Wrote 3 Python scripts for the team."}
    response = {"edits": [
        {"line_index": 2, "replacement": "Built tests for the API with Kubernetes."},
        {"line_index": 5, "replacement": "Wrote 30 Python scripts for the team."},
        {"line_index": 10, "replacement": "AWS Certified Solutions Architect."},
        {"line_index": 2, "replacement": "Built API tests."},
    ]}
    (edit,) = review_wording_edits(original, response)
    assert (edit.line_index, edit.before, edit.after) == (2, original[2], "• Built API tests.")
