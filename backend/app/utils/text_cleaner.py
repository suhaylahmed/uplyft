"""
Text cleaning and normalization utilities.
Improved to preserve resume-critical structure like em-dashes, separators,
and proper bullet normalisation without stripping content.

CRITICAL: All functions are DETERMINISTIC and do NOT use any LLM.
"""

import re
import unicodedata
from typing import List


# Unicode bullet characters to normalize
UNICODE_BULLETS = {
    "\u2022",  # bullet
    "\u2023",  # triangular bullet
    "\u2043",  # hyphen bullet
    "\u2219",  # bullet operator
    "\u25cf",  # black circle
    "\u25d8",  # inverse bullet
    "\u25e6",  # white bullet
    "\uf0b7",  # private use bullet (Word)
    "\u00b7",  # middle dot
    "\u2027",  # hyphenation point
}


class TextCleaner:
    """Utility class for text cleaning and normalization"""

    @staticmethod
    def normalize_text(text: str) -> str:
        """
        Normalize text for resume parsing.
        
        This function:
        - Replaces unicode bullets with standard dash
        - Removes extra whitespace
        - Removes repeated headers/footers
        - Removes page numbers
        - Normalizes unicode characters
        
        Args:
            text: Raw text to normalize
            
        Returns:
            Normalized text
        """
        if not text:
            return ""
        
        # 1. Normalize unicode (decompose then recompose)
        text = unicodedata.normalize("NFKC", text)
        
        # 2. Replace unicode bullets with dash
        for bullet in UNICODE_BULLETS:
            text = text.replace(bullet, "-")
        
        # 3. Replace various dash characters with standard hyphen
        text = text.replace("\u2013", "-")  # en-dash
        text = text.replace("\u2014", "-")  # em-dash
        text = text.replace("\u2212", "-")  # minus sign
        text = text.replace("\u2010", "-")  # hyphen
        text = text.replace("\u2011", "-")  # non-breaking hyphen
        
        # 4. Fix common PDF ligature artifacts
        ligature_map = {
            "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi",
            "\ufb04": "ffl", "\ufb00": "ff",
        }
        for lig, rep in ligature_map.items():
            text = text.replace(lig, rep)
        
        # 5. Remove control characters (except newlines and tabs)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        
        # 6. Remove page numbers (common patterns)
        # Pattern: "Page X of Y" or just "Page X"
        text = re.sub(r"\bPage\s+\d+\s+(?:of\s+\d+)?\b", "", text, flags=re.IGNORECASE)
        # Pattern: "Page X/Y"
        text = re.sub(r"^[ \t]*(?:Page[ \t]+)?\d{1,3}[ \t]*/[ \t]*\d{1,3}[ \t]*$", "", text, flags=re.IGNORECASE | re.MULTILINE)
        # Standalone page numbers, leaving four-digit years intact.
        text = re.sub(r"^[ \t]*\d{1,3}[ \t]*$", "", text, flags=re.MULTILINE)
        
        # 7. Remove common header/footer text
        header_footer_patterns = [
            r"^\s*(?:resume|cv|curriculum vitae)\s*$",
            r"^\s*\d+\s*of\s*\d+\s*$",
        ]
        for pattern in header_footer_patterns:
            text = re.sub(pattern, "", text, flags=re.IGNORECASE | re.MULTILINE)
        
        # 8. Remove excessive whitespace (but preserve newlines for structure)
        # Replace multiple spaces with single space
        text = re.sub(r"[ \t]+", " ", text)
        # Replace multiple newlines with double newline
        text = re.sub(r"\n{3,}", "\n\n", text)
        # Remove trailing whitespace from each line
        lines = [line.rstrip() for line in text.split("\n")]
        # Remove empty lines at start and end
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        
        text = "\n".join(lines)
        
        return text.strip()

    @staticmethod
    def clean_text(text: str) -> str:
        """
        Clean and normalize text content (aggressive).

        Args:
            text: Raw text to clean

        Returns:
            Cleaned and normalized text
        """
        if not text:
            return ""

        # Normalize unicode (decompose then recompose)
        text = unicodedata.normalize("NFKC", text)

        # Replace common unicode dashes/hyphens with ASCII hyphen for consistency
        text = text.replace("\u2013", "-").replace("\u2014", "-").replace("\u2212", "-")

        # Remove excessive whitespace (but preserve newlines)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Strip leading/trailing whitespace
        text = text.strip()

        return text

    @staticmethod
    def preserve_structure(text: str) -> str:
        """
        Clean text while preserving document structure.
        This is the primary cleaner used for resume text — it avoids stripping
        important characters like dashes, pipes, bullets that signify structure.

        Args:
            text: Raw text with structure

        Returns:
            Cleaned text with preserved structure
        """
        if not text:
            return ""

        # 1. Normalize unicode to composed form (fixes ligatures, encoding issues)
        text = unicodedata.normalize("NFKC", text)

        # 2. Replace problematic unicode characters that carry meaning
        # Em-dash / en-dash → keep as-is (they are used as separators)
        # But normalize the various forms:
        text = text.replace("\u2013", "–")    # en-dash
        text = text.replace("\u2014", "—")    # em-dash
        text = text.replace("\u2212", "–")    # minus sign
        text = text.replace("\u00b7", "•")    # middle dot → bullet
        text = text.replace("\uf0b7", "•")    # private use bullet (common in Word docs)
        text = text.replace("\u25cf", "•")    # black circle → bullet
        text = text.replace("\u2022", "•")    # bullet → bullet (normalize)

        # 3. Remove null bytes and other control chars (but keep tabs as spaces)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        text = text.replace("\t", "  ")       # tabs → 2 spaces (preserve indent signal)

        # 4. Fix common PDF text extraction artifacts
        # Ligatures: ﬁ→fi, ﬂ→fl, etc.
        ligature_map = {
            "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi",
            "\ufb04": "ffl", "\ufb00": "ff",
        }
        for lig, rep in ligature_map.items():
            text = text.replace(lig, rep)

        # 5. Split into lines and clean each
        lines = text.split("\n")
        cleaned_lines: List[str] = []

        for line in lines:
            # Strip trailing whitespace from each line (keep leading for indentation signal)
            line = line.rstrip()

            # Skip completely empty lines (we'll track them for blank-line preservation)
            if not line.strip():
                cleaned_lines.append("")
                continue

            # Normalize internal multiple spaces to single space
            # (but preserve leading spaces which signal indentation/bullets)
            leading = len(line) - len(line.lstrip())
            line_body = re.sub(r" {2,}", " ", line.lstrip())
            line = " " * leading + line_body

            cleaned_lines.append(line)

        # 6. Join and remove excessive consecutive blank lines (max 1)
        text = "\n".join(cleaned_lines)
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()

    @staticmethod
    def extract_sections(text: str, section_keywords: List[str]) -> dict:
        """
        Extract sections from structured text.

        Args:
            text: Document text
            section_keywords: List of section headers to look for

        Returns:
            Dictionary mapping section names to content
        """
        sections = {}
        current_section = "header"
        current_content: List[str] = []

        lines = text.split("\n")

        for line in lines:
            line_stripped = line.strip()
            line_lower = line_stripped.lower().rstrip(":")

            # Check if line is a section header keyword
            is_header = False
            for keyword in section_keywords:
                if re.fullmatch(keyword.lower(), line_lower, re.IGNORECASE):
                    # Save previous section
                    if current_content:
                        sections[current_section] = "\n".join(current_content).strip()

                    # Start new section
                    current_section = keyword
                    current_content = []
                    is_header = True
                    break

            if not is_header:
                current_content.append(line)

        # Save last section
        if current_content:
            sections[current_section] = "\n".join(current_content).strip()

        return sections

    @staticmethod
    def remove_html_tags(text: str) -> str:
        """
        Remove HTML tags from text.

        Args:
            text: Text potentially containing HTML

        Returns:
            Text with HTML tags removed
        """
        clean = re.sub(r"<[^>]+>", "", text)
        clean = re.sub(r"&nbsp;", " ", clean)
        clean = re.sub(r"&[a-z]+;", " ", clean)
        return clean.strip()

    @staticmethod
    def strip_markdown(text: str) -> str:
        """
        Remove markdown formatting from text.
        Handles common markdown syntax like headers, bold, italic, code, etc.

        Args:
            text: Text potentially containing markdown

        Returns:
            Text with markdown syntax removed
        """
        if not text:
            return ""

        # Remove markdown code blocks (```language ... ```)
        text = re.sub(r"```[\w]*\n.*?```", "", text, flags=re.DOTALL)
        text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)

        # Remove inline code (`code`)
        text = re.sub(r"`([^`]+)`", r"\1", text)

        # Remove headers (# Header, ## Header, etc.) - both at start of line and inline
        text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
        text = re.sub(r"\s*#+\s*", " ", text)  # Handle inline headers like "text ## Header"

        # Remove bold (**text** or __text__)
        text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
        text = re.sub(r"__([^_]+)__", r"\1", text)

        # Remove italic (*text* or _text_) - but not bullet points
        text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", text)
        text = re.sub(r"(?<!_)_([^_]+)_(?!_)", r"\1", text)

        # Remove strikethrough (~~text~~)
        text = re.sub(r"~~([^~]+)~~", r"\1", text)

        # Remove links [text](url) -> keep just the text
        text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)

        # Remove bare URLs <url>
        text = re.sub(r"<https?://[^>]+>", "", text)

        # Remove blockquotes (> quote)
        text = re.sub(r"^>\s*", "", text, flags=re.MULTILINE)

        # Remove horizontal rules (---, ***, ___)
        text = re.sub(r"^[-*_]{3,}\s*$", "", text, flags=re.MULTILINE)

        # Clean up extra whitespace
        text = re.sub(r"\s+", " ", text)

        return text.strip()
