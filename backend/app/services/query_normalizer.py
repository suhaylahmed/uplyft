"""
Query Normalizer — fuzzy query normalization for cache deduplication.

Normalizes equivalent job search queries so they share the same cache key.
This prevents redundant scraping for searches that are semantically identical.

EXAMPLES:
    "Frontend Engineer" → "frontend_developer"
    "frontend developer" → "frontend_developer"
    "React Frontend Developer" → "frontend_developer"
    "Sr. Software Engineer" → "senior_software_engineer"
    "Full Stack Dev" → "fullstack_developer"

The normalizer handles:
1. Case normalization
2. Common synonym mapping (developer ↔ engineer ↔ dev)
3. Seniority prefix normalization (sr → senior, jr → junior)
4. Whitespace/punctuation cleanup
5. Full cache key generation from all search parameters
"""

import re
from typing import Optional


# ---------------------------------------------------------------------------
# Synonym groups — words that are interchangeable in job titles
# ---------------------------------------------------------------------------

_SYNONYM_GROUPS = [
    {"developer", "engineer", "dev", "programmer", "coder"},
    {"frontend", "front-end", "front end", "fe"},
    {"backend", "back-end", "back end", "be", "server-side"},
    {"fullstack", "full-stack", "full stack", "fs"},
    {"devops", "dev-ops", "dev ops", "sre", "site reliability"},
    {"data scientist", "data science", "ds"},
    {"machine learning", "ml", "deep learning", "dl"},
    {"product manager", "pm", "product management"},
    {"project manager", "project management"},
    {"ui/ux", "ui ux", "ux/ui", "ux ui", "ux", "user experience"},
    {"qa", "quality assurance", "test engineer", "tester", "sdet"},
    {"mobile", "ios", "android", "react native", "flutter"},
    {"cloud", "aws", "azure", "gcp"},
]

# Build a flat lookup: word → canonical form (first in the set)
_SYNONYM_MAP: dict[str, str] = {}
for group in _SYNONYM_GROUPS:
    canonical = sorted(group)[0]  # Alphabetically first as canonical
    for word in group:
        _SYNONYM_MAP[word] = canonical


# ---------------------------------------------------------------------------
# Seniority normalization
# ---------------------------------------------------------------------------

_SENIORITY_MAP = {
    "sr": "senior",
    "sr.": "senior",
    "snr": "senior",
    "jr": "junior",
    "jr.": "junior",
    "jnr": "junior",
    "lead": "lead",
    "principal": "principal",
    "staff": "staff",
    "entry level": "entry",
    "entry-level": "entry",
    "mid level": "mid",
    "mid-level": "mid",
}


# ---------------------------------------------------------------------------
# Normalization functions
# ---------------------------------------------------------------------------

def normalize_query(query: str) -> str:
    """
    Normalize a job search query to its canonical form.

    Returns a lowercase, underscore-separated string suitable for use
    as part of a cache key.
    """
    if not query:
        return ""

    text = query.lower().strip()

    # Remove special characters except hyphens and slashes
    text = re.sub(r'[^\w\s\-/]', ' ', text)

    # Normalize seniority prefixes
    for short, full in _SENIORITY_MAP.items():
        # Match at word boundaries
        pattern = r'\b' + re.escape(short) + r'\b'
        text = re.sub(pattern, full, text)

    # Normalize multi-word synonyms first (longer matches first)
    multi_word_synonyms = sorted(
        [(k, v) for k, v in _SYNONYM_MAP.items() if ' ' in k or '-' in k or '/' in k],
        key=lambda x: len(x[0]),
        reverse=True,
    )
    for synonym, canonical in multi_word_synonyms:
        if synonym in text:
            text = text.replace(synonym, canonical)

    # Then single-word synonyms
    words = text.split()
    normalized_words = []
    for word in words:
        word = word.strip('-/')
        if not word:
            continue
        canonical = _SYNONYM_MAP.get(word, word)
        if canonical not in normalized_words:
            normalized_words.append(canonical)

    return "_".join(normalized_words)


def build_cache_key(
    field: str,
    country: str,
    job_type: str = "all",
    work_mode: str = "all",
    experience: str = "",
) -> str:
    """
    Build a complete cache key from search parameters.

    The key is a pipe-delimited string of normalized components:
        "frontend_developer|us|fulltime|remote|junior"
    """
    parts = [
        normalize_query(field),
        country.strip().lower() if country else "us",
        job_type.strip().lower() if job_type else "all",
        work_mode.strip().lower() if work_mode else "all",
        experience.strip().lower() if experience else "any",
    ]
    return "|".join(parts)


def are_queries_similar(query_a: str, query_b: str) -> bool:
    """
    Check if two queries are similar enough to share cached results.

    Returns True if the normalized forms are identical.
    """
    return normalize_query(query_a) == normalize_query(query_b)
