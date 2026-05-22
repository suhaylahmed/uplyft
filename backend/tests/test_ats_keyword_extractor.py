"""
Unit tests for the ATS keyword extractor (v3).

Validates that:
1. Known technical terms are correctly extracted.
2. Junk tokens (e.g., i.e., seeking, dynamic, etc.) NEVER appear in output.
3. Multi-word phrases are properly detected.
4. Edge cases (empty input, single word, all stopwords) are handled.
5. Matching logic uses word-boundaries to avoid substring false positives.
6. Debug mode can be enabled without breaking anything.
"""

import pytest
import sys
import os

# Add backend root to path so we can import the module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.job_matcher import (
    JobMatcher,
    _BLOCKED_WORDS,
    _JUNK_ABBREVIATIONS,
    _KNOWN_TECHNICAL_TERMS,
    _SOFT_KEYWORDS,
)


@pytest.fixture
def matcher():
    """Create a JobMatcher instance (no network calls needed for keyword tests)."""
    return JobMatcher()


# ── JUNK TOKEN LIST ──────────────────────────────────────────────────────
# These must NEVER appear in extraction output.
JUNK_TOKENS = [
    # Abbreviations / formatting
    "e.g", "e.g.", "eg", "i.e", "i.e.", "ie", "etc", "etc.", "vs", "vs.",
    # Generic verbs
    "seeking", "looking", "building", "developing", "maintaining",
    "collaborating", "participating", "writing", "reviewing",
    "troubleshooting", "debugging", "resolving", "monitoring",
    "evaluating", "coordinating", "performing", "conducting",
    # Generic adjectives
    "dynamic", "motivated", "ideal", "robust", "clean", "testable",
    "constructive", "innovative", "passionate", "talented", "skilled",
    "experienced", "qualified", "responsible", "creative", "critical",
    "essential", "preferred", "desired", "highly", "excellent", "strong",
    "good", "great", "proven", "effective", "efficient", "solid",
    # HR / structural words
    "bachelor", "degree", "field", "candidate", "requirements",
    "qualifications", "responsibilities", "opportunity", "familiarity",
    "proficiency", "knowledge", "understanding", "expertise",
    "experience", "skills", "ability",
    # Generic nouns
    "team", "teams", "company", "role", "position", "issues", "feedback",
    "reviews", "practices", "production", "applications", "software",
    "engineer", "developer", "cross", "functional", "code", "data",
    "learning", "machine", "science", "infrastructure",
    # Common filler
    "nice", "please", "well", "also", "just", "new", "growing",
]


# ═════════════════════════════════════════════════════════════════════════
# Test 1: Junk tokens must never appear
# ═════════════════════════════════════════════════════════════════════════

REALISTIC_JOB_DESCRIPTION = """
About the Role:
We are seeking a dynamic and highly motivated Software Engineer to join our growing team.
The ideal candidate will be responsible for developing, testing, and maintaining software
applications (e.g., microservices, APIs). This role requires strong problem-solving skills.

Requirements:
- Proficiency in Python, JavaScript, and TypeScript
- Experience with React, Node.js, and Django
- Familiarity with cloud platforms (e.g., AWS, GCP, Azure)
- Strong understanding of SQL and NoSQL databases (i.e., PostgreSQL, MongoDB)
- Experience with Docker, Kubernetes, and CI/CD pipelines
- Knowledge of Git version control and GitHub Actions
- Excellent communication and teamwork skills etc.

Nice to have:
- Experience with machine learning or data science
- Knowledge of GraphQL and REST API design
- Familiarity with Terraform and Infrastructure as Code
"""


def test_no_junk_tokens(matcher):
    """No junk token should ever appear in the extracted keywords."""
    keywords = matcher._extract_ats_keywords(REALISTIC_JOB_DESCRIPTION, "Software Engineer")
    kw_set = set(keywords)
    for junk in JUNK_TOKENS:
        assert junk not in kw_set, f"Junk token '{junk}' found in extracted keywords!"


def test_eg_never_extracted(matcher):
    """Specifically test that 'e.g' and 'i.e' are never extracted."""
    text = "Use tools (e.g., Python, React) and platforms (i.e., AWS, Azure) etc."
    keywords = matcher._extract_ats_keywords(text, "Developer")
    kw_set = set(keywords)
    assert "e.g" not in kw_set
    assert "e.g." not in kw_set
    assert "i.e" not in kw_set
    assert "i.e." not in kw_set
    assert "eg" not in kw_set
    assert "ie" not in kw_set
    assert "etc" not in kw_set
    assert "etc." not in kw_set


def test_seeking_never_extracted(matcher):
    """The word 'seeking' must never appear as an ATS keyword."""
    text = "We are seeking a talented Python developer with experience in React and Docker."
    keywords = matcher._extract_ats_keywords(text, "Python Developer")
    kw_set = set(keywords)
    assert "seeking" not in kw_set
    assert "talented" not in kw_set
    # But actual tech terms should be there
    assert "python" in kw_set
    assert "react" in kw_set
    assert "docker" in kw_set


# ═════════════════════════════════════════════════════════════════════════
# Test 2: Known technical terms ARE extracted
# ═════════════════════════════════════════════════════════════════════════

def test_technical_terms_extracted(matcher):
    """Known technical terms must be extracted from job descriptions."""
    keywords = matcher._extract_ats_keywords(REALISTIC_JOB_DESCRIPTION, "Software Engineer")
    kw_set = set(keywords)
    expected_present = [
        "python", "javascript", "typescript", "react", "node.js", "django",
        "aws", "gcp", "azure", "sql", "nosql", "postgresql", "mongodb",
        "docker", "kubernetes", "ci/cd", "git", "github", "github actions",
        "graphql", "rest api", "terraform", "microservices",
    ]
    for term in expected_present:
        assert term in kw_set, f"Expected technical term '{term}' not found in output"


def test_multi_word_phrases_extracted(matcher):
    """Multi-word technical phrases should be preserved as phrases."""
    keywords = matcher._extract_ats_keywords(REALISTIC_JOB_DESCRIPTION, "Software Engineer")
    kw_set = set(keywords)
    assert "machine learning" in kw_set
    assert "data science" in kw_set
    assert "infrastructure as code" in kw_set
    assert "rest api" in kw_set
    assert "github actions" in kw_set


# ═════════════════════════════════════════════════════════════════════════
# Test 3: Edge cases
# ═════════════════════════════════════════════════════════════════════════

def test_empty_input(matcher):
    """Empty input should return empty list."""
    assert matcher._extract_ats_keywords("", "Developer") == []
    assert matcher._extract_ats_keywords("", "") == []


def test_all_stopwords(matcher):
    """Input consisting entirely of stopwords should return empty or near-empty."""
    text = "We are looking for a strong candidate who will be responsible for working with the team."
    keywords = matcher._extract_ats_keywords(text, "")
    # Everything in this text is a blocked word
    kw_set = set(keywords)
    for junk in JUNK_TOKENS:
        assert junk not in kw_set


def test_single_technical_term(matcher):
    """A job description with just one technical term should extract it."""
    text = "Must know Python."
    keywords = matcher._extract_ats_keywords(text, "Developer")
    assert "python" in set(keywords)


def test_short_acronyms_pass(matcher):
    """Short acronyms like AI, ML, NLP should be extracted if present."""
    text = "Experience with AI and ML models. NLP experience preferred."
    keywords = matcher._extract_ats_keywords(text, "ML Engineer")
    kw_set = set(keywords)
    assert "nlp" in kw_set


# ═════════════════════════════════════════════════════════════════════════
# Test 4: ATS match calculation
# ═════════════════════════════════════════════════════════════════════════

def test_ats_match_word_boundary(matcher):
    """ATS matching should use word boundaries, not substring matching."""
    # 'sql' should NOT match 'sequel'
    keywords = ["sql", "python"]
    resume_text = "I know sequel databases and python programming."
    _, matched = matcher._calculate_ats_match(keywords, resume_text)
    matched_set = set(matched)
    assert "sql" not in matched_set, "'sql' should not match 'sequel'"
    assert "python" in matched_set


def test_ats_match_empty_keywords(matcher):
    """Empty keyword list should return 0% and empty matches."""
    pct, matched = matcher._calculate_ats_match([], "Some resume text")
    assert pct == 0
    assert matched == []


def test_ats_match_empty_resume(matcher):
    """Empty resume should return 0% and empty matches."""
    pct, matched = matcher._calculate_ats_match(["python", "react"], "")
    assert pct == 0
    assert matched == []


def test_ats_match_single_keyword_not_100(matcher):
    """A single keyword match should NOT produce 100% due to confidence penalty."""
    pct, _ = matcher._calculate_ats_match(["python"], "I know python well")
    assert pct < 100, f"Single keyword match gave {pct}%, expected < 100%"


# ═════════════════════════════════════════════════════════════════════════
# Test 5: No n-gram artefacts
# ═════════════════════════════════════════════════════════════════════════

def test_no_ngram_artefacts(matcher):
    """N-gram extraction should not produce artefacts with leading/trailing stopwords."""
    keywords = matcher._extract_ats_keywords(REALISTIC_JOB_DESCRIPTION, "Software Engineer")
    kw_set = set(keywords)
    artefacts = [
        "and django", "sql and", "with react", "terraform and",
        "graphql and", "and nosql", "and typescript", "and github",
        "with docker", "with terraform", "sql and nosql",
        "terraform and infrastructure",
    ]
    for artefact in artefacts:
        assert artefact not in kw_set, f"N-gram artefact '{artefact}' found in output!"


# ═════════════════════════════════════════════════════════════════════════
# Test 6: Deduplication
# ═════════════════════════════════════════════════════════════════════════

def test_no_duplicates(matcher):
    """There should be no duplicate keywords in the output."""
    keywords = matcher._extract_ats_keywords(REALISTIC_JOB_DESCRIPTION, "Software Engineer")
    assert len(keywords) == len(set(keywords)), "Duplicate keywords found!"


def test_case_insensitive_dedup(matcher):
    """Keywords should be deduplicated case-insensitively."""
    text = "Python python PYTHON JavaScript javascript"
    keywords = matcher._extract_ats_keywords(text, "Developer")
    python_count = sum(1 for k in keywords if k.lower() == "python")
    assert python_count == 1, f"Found {python_count} instances of 'python'"


# ═════════════════════════════════════════════════════════════════════════
# Test 7: Debug mode
# ═════════════════════════════════════════════════════════════════════════

def test_debug_mode_does_not_crash(matcher):
    """Debug mode should work without errors (logging output is fine)."""
    keywords = matcher._extract_ats_keywords_v3(
        REALISTIC_JOB_DESCRIPTION, "Software Engineer", debug=True
    )
    assert isinstance(keywords, list)
    assert len(keywords) > 0


# ═════════════════════════════════════════════════════════════════════════
# Test 8: Performance
# ═════════════════════════════════════════════════════════════════════════

def test_performance_large_text(matcher):
    """Extraction should complete in under 1 second for a large job description."""
    import time
    # Repeat the job description 10x to simulate a very large text
    large_text = REALISTIC_JOB_DESCRIPTION * 10
    start = time.time()
    keywords = matcher._extract_ats_keywords(large_text, "Software Engineer")
    elapsed = time.time() - start
    assert elapsed < 1.0, f"Extraction took {elapsed:.2f}s, expected < 1.0s"
    assert len(keywords) > 0


# ═════════════════════════════════════════════════════════════════════════
# Test 9: Blocked word coverage
# ═════════════════════════════════════════════════════════════════════════

def test_blocked_words_comprehensive():
    """Verify that key junk patterns are in the blocked words set."""
    must_be_blocked = [
        "seeking", "dynamic", "motivated", "responsible", "growing",
        "robust", "clean", "testable", "constructive", "troubleshoot",
        "debug", "familiarity", "proficiency", "bachelor", "degree",
        "field", "participate", "collaborate", "write", "feedback",
        "software", "engineer", "developer", "design", "following",
    ]
    for word in must_be_blocked:
        assert word in _BLOCKED_WORDS, f"'{word}' is NOT in _BLOCKED_WORDS!"


def test_junk_abbreviations_comprehensive():
    """Verify that abbreviation junk is in the junk abbreviations set."""
    must_be_junk = ["e.g", "e.g.", "i.e", "i.e.", "etc", "etc.", "eg", "ie"]
    for abbrev in must_be_junk:
        assert abbrev in _JUNK_ABBREVIATIONS, f"'{abbrev}' is NOT in _JUNK_ABBREVIATIONS!"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
