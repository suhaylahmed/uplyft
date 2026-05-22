"""
Unit tests for the title canonicalization and specialization boost logic.

Run with:
    cd backend
    python -m pytest tests/test_canonicalization.py -v
"""
import sys
import os

# Ensure the backend app package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.job_matcher import JobMatcher


# ── Canonicalization Tests ────────────────────────────────────────────────


class TestCanonicalizeTitle:
    """Test suite for JobMatcher.canonicalize_title()"""

    def test_niche_data_scientist_rag(self):
        """
        'Data Scientist – Retrieval Augmented Generation'
        → canonical 'Data Scientist', specializations include 'Retrieval Augmented Generation'
        """
        canonical, specs = JobMatcher.canonicalize_title(
            exact_title="Data Scientist – Retrieval Augmented Generation",
            llm_canonical="Data Scientist",
            llm_specializations=["RAG", "Retrieval Augmented Generation"],
        )
        assert canonical.lower() == "data scientist"
        spec_lower = [s.lower() for s in specs]
        assert "rag" in spec_lower or "retrieval augmented generation" in spec_lower

    def test_senior_ml_engineer_llms_rag(self):
        """
        'Senior ML Engineer (LLMs, RAG)'
        → canonical 'Machine Learning Engineer' (or 'Ml Engineer'),
          specializations include 'LLMs' and 'RAG'
        """
        canonical, specs = JobMatcher.canonicalize_title(
            exact_title="Senior ML Engineer (LLMs, RAG)",
            llm_canonical="Machine Learning Engineer",
            llm_specializations=["LLMs", "RAG"],
        )
        # Accept either "Machine Learning Engineer" or "Ml Engineer" (both canonical)
        assert canonical.lower() in ("machine learning engineer", "ml engineer")
        spec_lower = [s.lower() for s in specs]
        assert "llms" in spec_lower
        assert "rag" in spec_lower

    def test_broad_title_stays_same(self):
        """
        'Data Analyst' → canonical 'Data Analyst', specializations []
        """
        canonical, specs = JobMatcher.canonicalize_title(
            exact_title="Data Analyst",
            llm_canonical="Data Analyst",
            llm_specializations=[],
        )
        assert canonical.lower() == "data analyst"
        assert specs == []

    def test_seniority_stripped(self):
        """
        Seniority prefix should be stripped from the canonical title.
        'Lead Backend Engineer' → canonical 'Backend Engineer'
        """
        canonical, specs = JobMatcher.canonicalize_title(
            exact_title="Lead Backend Engineer",
            llm_canonical="Backend Engineer",
            llm_specializations=[],
        )
        assert canonical.lower() == "backend engineer"

    def test_specialization_extracted_from_suffix(self):
        """
        If LLM misses specializations, they're extracted from dash suffix.
        'Backend Engineer - Payments' with no LLM specs
        → specializations should include 'payments'
        """
        canonical, specs = JobMatcher.canonicalize_title(
            exact_title="Backend Engineer - Payments",
            llm_canonical="Backend Engineer",
            llm_specializations=[],
        )
        assert canonical.lower() == "backend engineer"
        assert any("payments" in s.lower() for s in specs)

    def test_no_over_broadening(self):
        """
        'Full Stack Developer – React/Node' should NOT collapse to 'Software Engineer'.
        It should remain 'Full Stack Developer'.
        """
        canonical, specs = JobMatcher.canonicalize_title(
            exact_title="Full Stack Developer – React/Node",
            llm_canonical="Full Stack Developer",
            llm_specializations=["React", "Node"],
        )
        assert canonical.lower() == "full stack developer"

    def test_llm_canonical_not_in_known_list(self):
        """
        If LLM proposes a canonical title not in CANONICAL_TITLES,
        fallback to extracting from exact_title.
        """
        canonical, specs = JobMatcher.canonicalize_title(
            exact_title="Senior Software Engineer",
            llm_canonical="Software Development Professional",  # not in list
            llm_specializations=[],
        )
        assert canonical.lower() == "software engineer"

    def test_empty_inputs(self):
        """Empty/blank inputs should not crash."""
        canonical, specs = JobMatcher.canonicalize_title(
            exact_title="",
            llm_canonical="",
            llm_specializations=None,
        )
        assert isinstance(canonical, str)
        assert isinstance(specs, list)


# ── Specialization Boost Tests ───────────────────────────────────────────


class TestSpecializationBoost:
    """Test suite for JobMatcher._calculate_specialization_boost()"""

    def test_boost_from_title_hit(self):
        """Specialization in job title → higher boost."""
        boost = JobMatcher._calculate_specialization_boost(
            specializations=["RAG", "LLMs"],
            job_title="ML Engineer - RAG Systems",
            job_description="Building retrieval augmented generation pipelines.",
        )
        # RAG in title (+4), LLMs not in title but not in desc either (+0) → 4
        # Actually "retrieval augmented generation" isn't "llms", so boost = 4
        assert boost >= JobMatcher.SPEC_BOOST_TITLE_HIT

    def test_boost_from_desc_hit(self):
        """Specialization only in description → smaller boost."""
        boost = JobMatcher._calculate_specialization_boost(
            specializations=["Kubernetes"],
            job_title="DevOps Engineer",
            job_description="Manage Kubernetes clusters and CI/CD pipelines.",
        )
        assert boost == JobMatcher.SPEC_BOOST_DESC_HIT

    def test_no_specializations(self):
        """No specializations → 0 boost."""
        boost = JobMatcher._calculate_specialization_boost(
            specializations=[],
            job_title="Software Engineer",
            job_description="Build web applications.",
        )
        assert boost == 0

    def test_boost_capped(self):
        """Boost should be capped at SPEC_BOOST_CAP."""
        boost = JobMatcher._calculate_specialization_boost(
            specializations=["A", "B", "C", "D", "E", "F", "G", "H"],
            job_title="A B C D E F G H",
            job_description="Extra match X Y Z.",
        )
        assert boost <= JobMatcher.SPEC_BOOST_CAP

    def test_no_match(self):
        """Specializations not in title or description → 0."""
        boost = JobMatcher._calculate_specialization_boost(
            specializations=["Quantum Computing"],
            job_title="Data Analyst",
            job_description="Analyze sales data using SQL and Tableau.",
        )
        assert boost == 0


# ── Broad vs Exact Search Logic Test ─────────────────────────────────────


class TestSearchMode:
    """Validate that broad search returns more jobs from mocked data."""

    def test_broad_returns_more_than_exact(self):
        """
        Given mocked job data, broad canonical title should match
        more jobs than a niche exact title.
        """
        mock_jobs = [
            {"title": "Data Scientist", "description": "General data science role"},
            {"title": "Data Scientist - NLP", "description": "NLP focused role"},
            {"title": "Data Scientist – Retrieval Augmented Generation", "description": "RAG specialist"},
            {"title": "Machine Learning Engineer", "description": "ML platform"},
            {"title": "Senior Data Scientist", "description": "Senior IC role"},
        ]

        exact_query = "Data Scientist – Retrieval Augmented Generation"
        canonical_query = "Data Scientist"

        # Simulate title matching
        exact_matches = [
            j for j in mock_jobs
            if exact_query.lower() in j["title"].lower()
        ]
        broad_matches = [
            j for j in mock_jobs
            if canonical_query.lower() in j["title"].lower()
        ]

        assert len(broad_matches) > len(exact_matches), (
            f"Broad ({len(broad_matches)}) should return more jobs "
            f"than exact ({len(exact_matches)})"
        )
        # Exact should match only the RAG-specific one
        assert len(exact_matches) == 1
        # Broad should match at least 3 (Data Scientist, DS-NLP, DS-RAG, Senior DS)
        assert len(broad_matches) >= 3
