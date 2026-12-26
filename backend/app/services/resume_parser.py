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

    # Short lines leave the right of a single-column page sparse. Only split when more
    # rows have a gutter at the boundary than have a sentence running across it.
    split_rows = crossing_rows = 0
    for row in _group_rows(words):
        left = [w["x1"] for w in row if w["x0"] < best_gap_center]
        right = [w["x0"] for w in row if w["x0"] >= best_gap_center]
        if left and max(left) > best_gap_center:
            crossing_rows += 1
        elif right and (not left or min(right) - max(left) >= 12):
            split_rows += 1
        elif right:
            crossing_rows += 1
    if split_rows < 3 or split_rows <= crossing_rows:
        return None

    return best_gap_center


def _group_rows(words, y_tolerance=5):
    """Group words that share a baseline, reading each row left to right."""
    rows = []
    for word in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if rows and abs(word["top"] - rows[-1][0]["top"]) < y_tolerance:
            rows[-1].append(word)
        else:
            rows.append([word])
    # A bullet or date can sit slightly off the baseline, so order by x within the row.
    return [sorted(row, key=lambda w: w["x0"]) for row in rows]


def _extract_lines_from_words(words, y_tolerance=5):
    """Join the words of each row into a line of text."""
    lines = [" ".join(word["text"] for word in row) for row in _group_rows(words, y_tolerance)]
    # Fonts without a Unicode map expose their bullet glyph as "(cid:N)".
    lines = [re.sub(r"^\(cid:\d+\)\s*", "- ", line) for line in lines]
    return [re.sub(r"\s*\(cid:\d+\)", "", line) for line in lines]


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


def _docx_line(paragraph) -> str:
    """Return paragraph text, restoring the bullet that Word keeps in formatting."""
    text = paragraph.text.strip()
    style = (paragraph.style.name or "") if paragraph.style is not None else ""
    properties = paragraph._p.pPr
    numbering = properties.numPr if properties is not None else None
    if numbering is not None and numbering.numId is not None:
        is_list = numbering.numId.val != 0  # Zero means the numbering was removed.
    else:  # "List Paragraph" on its own is only an indent.
        is_list = style.startswith(("List Bullet", "List Number"))
    if text and is_list and not style.startswith("Heading") and not re.match(r"[-•●▪–]\s", text):
        return f"- {text}"
    return text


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
        text = _docx_line(paragraph)
        if text:
            lines.append(text)
    
    # Extract text from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                lines.extend(filter(None, map(_docx_line, cell.paragraphs)))
    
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