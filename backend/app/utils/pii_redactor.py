"""
PII (Personally Identifiable Information) redaction utilities.

This module provides deterministic regex-based redaction of PII before
data is sent to external APIs (LLMs, etc.).

Redacted data:
- Email addresses
- Phone numbers (US/international formats)
- Physical addresses (basic pattern matching)
- SSN patterns
- Credit card patterns
"""

import re
from typing import Pattern


class PIIRedactor:
    """
    Redacts PII from text using regex patterns.
    
    This is a defense-in-depth measure to prevent accidental PII
disclosure to third-party APIs (LLMs).
    """

    # Regex patterns for PII detection
    PATTERNS: dict[str, Pattern] = {
        # Email addresses
        "email": re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        ),
        
        # Phone numbers (various formats)
        # Matches: (123) 456-7890, 123-456-7890, 123.456.7890, +1 123 456 7890
        "phone": re.compile(
            r'(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}'
        ),
        
        # Social Security Numbers (SSN)
        # Matches: 123-45-6789, 123 45 6789
        "ssn": re.compile(
            r'\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b'
        ),
        
        # Credit card numbers (basic pattern)
        # Matches: 1234-5678-9012-3456, 1234 5678 9012 3456
        "credit_card": re.compile(
            r'\b(?:\d{4}[-\s]?){3}\d{4}\b'
        ),
        
        # Physical addresses (simplified - matches common patterns)
        # Matches: "123 Main Street", "456 Oak Ave, Apt 2B"
        "street_address": re.compile(
            r'\d+\s+[A-Za-z0-9\s]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Way|Court|Ct|Plaza|Circle|Cir|Highway|Hwy|Suite|Ste|Apt|Unit)\b',
            re.IGNORECASE
        ),
    }

    # Replacement strings
    REPLACEMENTS = {
        "email": "[EMAIL_REDACTED]",
        "phone": "[PHONE_REDACTED]",
        "ssn": "[SSN_REDACTED]",
        "credit_card": "[CC_REDACTED]",
        "street_address": "[ADDRESS_REDACTED]",
    }

    @classmethod
    def redact(cls, text: str) -> str:
        """
        Redact all PII from the given text.
        
        Args:
            text: Input text that may contain PII
            
        Returns:
            Text with PII replaced by redaction markers
            
        Example:
            >>> redactor = PIIRedactor()
            >>> redactor.redact("Contact me at john@example.com or 555-1234")
            "Contact me at [EMAIL_REDACTED] or [PHONE_REDACTED]"
        """
        if not text:
            return text
            
        result = text
        for pii_type, pattern in cls.PATTERNS.items():
            replacement = cls.REPLACEMENTS[pii_type]
            result = pattern.sub(replacement, result)
        
        return result

    @classmethod
    def redact_emails(cls, text: str) -> str:
        """Redact only email addresses."""
        if not text:
            return text
        return cls.PATTERNS["email"].sub(cls.REPLACEMENTS["email"], text)

    @classmethod
    def redact_phones(cls, text: str) -> str:
        """Redact only phone numbers."""
        if not text:
            return text
        return cls.PATTERNS["phone"].sub(cls.REPLACEMENTS["phone"], text)

    @classmethod
    def has_pii(cls, text: str) -> bool:
        """
        Check if text contains any recognizable PII.
        
        Returns:
            True if PII patterns are detected
        """
        if not text:
            return False
            
        for pattern in cls.PATTERNS.values():
            if pattern.search(text):
                return True
        return False

    @classmethod
    def get_pii_types(cls, text: str) -> list[str]:
        """
        Get list of PII types found in text.
        
        Returns:
            List of PII type names (e.g., ["email", "phone"])
        """
        if not text:
            return []
            
        found = []
        for pii_type, pattern in cls.PATTERNS.items():
            if pattern.search(text):
                found.append(pii_type)
        return found


# Convenience function for simple redaction
def redact_pii(text: str) -> str:
    """Redact all PII from text. Convenience wrapper around PIIRedactor."""
    return PIIRedactor.redact(text)
