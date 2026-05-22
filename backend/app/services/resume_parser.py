"""
Resume parsing service for PDF and DOCX files.
Enhanced with layout-aware extraction, better multi-column support,
and improved structure preservation.

CRITICAL: This parser is DETERMINISTIC and does NOT use any LLM.
All extraction is done locally via regex and heuristics.
"""

import io
import re
from typing import Optional
from pathlib import Path

import pdfplumber
from docx import Document

from app.utils.text_cleaner import TextCleaner


class ResumeParser:
    """Service for extracting and parsing resume content"""

    def __init__(self):
        self.text_cleaner = TextCleaner()
        self.section_keywords = [
            "summary", "objective", "experience", "education",
            "skills", "projects", "certifications", "achievements",
            "awards", "publications", "languages", "interests", "qualifications",
            "volunteering", "volunteer", "references",
        ]

    def parse(self, file_content: bytes, filename: str) -> str:
        """
        Parse resume file and extract structured text.

        Args:
            file_content: Binary file content
            filename: Original filename with extension

        Returns:
            Cleaned, structured resume text

        Raises:
            ValueError: If file type is not supported
        """
        file_extension = Path(filename).suffix.lower()

        if file_extension == '.pdf':
            return self._parse_pdf(file_content)
        elif file_extension == '.docx':
            return self._parse_docx(file_content)
        else:
            raise ValueError(f"Unsupported file type: {file_extension}")

    # ──────────────────────────────────────────────────────────────────────────
    # PDF Parsing - Layout-aware word-based extraction
    # ──────────────────────────────────────────────────────────────────────────

    def _parse_pdf(self, file_content: bytes) -> str:
        """
        Extract text from PDF using layout-aware word-based extraction.
        Prevents column corruption and improves accuracy.
        """
        try:
            text = extract_text_from_pdf(file_content)
        except Exception as e:
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")
        
        if not text or len(text.strip()) < 50:
            raise ValueError("No text could be extracted from PDF – the file may be image-based or corrupted.")
        
        # Clean and normalize the text
        cleaned = self.text_cleaner.normalize_text(text)
        return cleaned

    # ──────────────────────────────────────────────────────────────────────────
    # DOCX Parsing
    # ──────────────────────────────────────────────────────────────────────────

    def _parse_docx(self, file_content: bytes) -> str:
        """
        Extract text from DOCX file.
        Handles paragraphs, headings, and tables.
        """
        try:
            text = extract_text_from_docx(file_content)
        except Exception as e:
            raise ValueError(f"Failed to extract text from DOCX: {str(e)}")
        
        if not text or len(text.strip()) < 50:
            raise ValueError("No text could be extracted from DOCX")
        
        # Clean and normalize the text
        cleaned = self.text_cleaner.normalize_text(text)
        return cleaned

    def extract_sections(self, resume_text: str) -> dict:
        """
        Extract structured sections from resume text.

        Args:
            resume_text: Cleaned resume text

        Returns:
            Dictionary of section names to content
        """
        return self.text_cleaner.extract_sections(resume_text, self.section_keywords)


# ──────────────────────────────────────────────────────────────────────────────
# EXTRACT TEXT FUNCTIONS - Standalone for direct use
# ──────────────────────────────────────────────────────────────────────────────

def _detect_column_boundary(words, page_width):
    """Detect column boundary X position, or None if single-column."""
    if len(words) < 10 or page_width < 100:
        return None

    bin_count = 50
    bin_width = page_width / bin_count
    bins = [0] * bin_count

    for w in words:
        b = min(int(w["x0"] / bin_width), bin_count - 1)
        bins[b] += 1

    # Find longest run of empty/near-empty bins in middle 60%
    start_bin = int(bin_count * 0.2)
    end_bin = int(bin_count * 0.8)
    best_gap = 0
    best_gap_center = 0
    run_start = -1
    run_len = 0

    for b in range(start_bin, end_bin):
        if bins[b] <= 1:
            if run_start < 0:
                run_start = b
            run_len += 1
        else:
            if run_len > best_gap:
                best_gap = run_len
                best_gap_center = (run_start + run_len / 2) * bin_width
            run_start = -1
            run_len = 0

    if run_len > best_gap:
        best_gap = run_len
        best_gap_center = (run_start + run_len / 2) * bin_width

    gap_width = best_gap * bin_width
    if gap_width < page_width * 0.05:
        return None

    return best_gap_center


def _extract_lines_from_words(words, y_tolerance=5):
    """Group words into lines by Y-coordinate proximity."""
    if not words:
        return []
    words_sorted = sorted(words, key=lambda w: (w["top"], w["x0"]))
    result_lines = []
    current_line = []
    last_top = None
    for word in words_sorted:
        if last_top is None:
            current_line.append(word["text"])
            last_top = word["top"]
        elif abs(word["top"] - last_top) < y_tolerance:
            current_line.append(word["text"])
        else:
            if current_line:
                result_lines.append(" ".join(current_line))
            current_line = [word["text"]]
            last_top = word["top"]
    if current_line:
        result_lines.append(" ".join(current_line))
    return result_lines


def extract_text_from_pdf(file_content: bytes) -> str:
    """
    Extract text from PDF using layout-aware word-based extraction.
    
    This approach:
    - Extracts words individually with position info
    - Detects multi-column layouts via X-position histogram gap analysis
    - For multi-column pages, extracts each column separately to prevent
      words from different columns merging into a single line
    - For single-column pages, groups words into lines by Y-coordinate
    
    Args:
        file_content: PDF file content as bytes
        
    Returns:
        Extracted text as string
    """
    lines = []

    with pdfplumber.open(io.BytesIO(file_content)) as pdf:
        for page in pdf.pages:
            words = page.extract_words()

            if not words:
                continue

            boundary = _detect_column_boundary(words, page.width)

            if boundary is not None:
                left_words = [w for w in words if w["x0"] < boundary]
                right_words = [w for w in words if w["x0"] >= boundary]
                left_lines = _extract_lines_from_words(left_words)
                right_lines = _extract_lines_from_words(right_words)
                lines.extend(left_lines)
                lines.append("")
                lines.extend(right_lines)
            else:
                lines.extend(_extract_lines_from_words(words))

    return "\n".join(lines)


def extract_text_from_docx(file_content: bytes) -> str:
    """
    Extract text from DOCX file.
    
    Extracts:
    - Paragraph text
    - Table text (row by row)
    
    Args:
        file_content: DOCX file content as bytes
        
    Returns:
        Extracted text as string
    """
    doc = Document(io.BytesIO(file_content))
    lines = []
    
    # Extract paragraphs
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            lines.append(text)
    
    # Extract text from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text = cell.text.strip()
                if text:
                    lines.append(text)
    
    return "\n".join(lines)


def extract_text(file_path: str) -> str:
    """
    Extract text from file based on file extension.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Extracted text
        
    Raises:
        Exception: If file type is unsupported
    """
    if file_path.endswith(".pdf"):
        with open(file_path, "rb") as f:
            return extract_text_from_pdf(f.read())
    elif file_path.endswith(".docx"):
        with open(file_path, "rb") as f:
            return extract_text_from_docx(f.read())
    else:
        raise Exception("Unsupported file type")