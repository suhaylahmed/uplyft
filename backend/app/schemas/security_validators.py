"""
Security-hardened Pydantic validators and constraints.

This module provides common validation constraints to prevent:
- Oversized inputs (DoS)
- Injection attacks
- Unexpected fields
"""

from typing import Annotated
from pydantic import Field, StringConstraints
import re

# ── String Length Constraints ──────────────────────────────────────────────────

# Names (people, companies, etc.)
SafeNameStr = Annotated[str, StringConstraints(max_length=200)]

# Job titles, role names
JobTitleStr = Annotated[str, StringConstraints(max_length=200)]

# Long text fields (descriptions, summaries)
LongTextStr = Annotated[str, StringConstraints(max_length=15000)]

# Medium text fields (bullet points, short descriptions)
MediumTextStr = Annotated[str, StringConstraints(max_length=5000)]

# Short text fields (titles, headers)
ShortTextStr = Annotated[str, StringConstraints(max_length=500)]

# Email (validated by EmailStr, but add max length)
SafeEmailStr = Annotated[str, StringConstraints(max_length=255)]

# URLs (for validation patterns)
URL_MAX_LENGTH = 2000

# IDs and tokens
IDStr = Annotated[str, StringConstraints(max_length=100)]


# ── Regex Patterns ─────────────────────────────────────────────────────────────

# Safe alphanumeric with spaces, dashes, underscores
SAFE_NAME_PATTERN = re.compile(r'^[\w\s\-\.]+$')

# No HTML/script tags (basic check)
NO_SCRIPT_PATTERN = re.compile(r'<\s*script|<\s*iframe|<\s*object|<\s*embed', re.IGNORECASE)


# ── Pydantic Config ───────────────────────────────────────────────────────────

def strict_model_config():
    """
    Returns a strict model configuration that:
    - Rejects unexpected fields (extra="forbid")
    - Validates all assignments
    - Strict type checking
    """
    return {
        "extra": "forbid",
        "validate_assignment": True,
        "strict": True,
        "str_strip_whitespace": True,
    }


# ── Validation Functions ───────────────────────────────────────────────────────

def validate_no_html(value: str) -> str:
    """Validate that string doesn't contain script tags."""
    if NO_SCRIPT_PATTERN.search(value):
        raise ValueError("Input contains prohibited HTML/script content")
    return value


def validate_safe_name(value: str) -> str:
    """Validate that name contains only safe characters."""
    if not SAFE_NAME_PATTERN.match(value):
        raise ValueError("Name contains invalid characters")
    return value
