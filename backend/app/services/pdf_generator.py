"""
PDF generation service for resume and cover letter
"""

import re
from datetime import datetime

import fitz  # PyMuPDF

_SECTION = re.compile(
    r"^(?:(?:professional |career )?summary|profile|objective|(?:work |professional |additional )?experience|"
    r"employment(?: history)?|education|(?:technical )?skills|(?:personal )?projects|certifications?|awards|"
    r"achievements|languages|interests|publications|volunteering|volunteer experience|references):?$",
    re.IGNORECASE,
)
_BULLET = re.compile(r"^\s*[-•●▪–]\s+")


class _Page:
    """Write wrapped lines down a page, starting a new page when one fills up."""

    def __init__(self, margin: float):
        self.doc = fitz.open()
        self.margin = margin
        # These fonts cover accented, Greek and Cyrillic text, with a fallback for other scripts.
        self.regular, self.bold = fitz.Font("helv"), fitz.Font("hebo")
        self._new_page()

    def _new_page(self):
        self.page = self.doc.new_page()
        self.y = self.margin

    def _wrap(self, text: str, font, size: float, width: float) -> list[str]:
        lines, current = [], ""
        for word in text.split():
            candidate = f"{current} {word}" if current else word
            if font.text_length(candidate, size) <= width:
                current = candidate
                continue
            if current:
                lines.append(current)
            # Break a single word, such as a long URL, that is wider than the line.
            while font.text_length(word, size) > width:
                cut = next(i for i in range(len(word) - 1, 0, -1)
                           if i == 1 or font.text_length(word[:i], size) <= width)
                lines.append(word[:cut])
                word = word[cut:]
            current = word
        return lines + [current] if current else lines

    def write(self, text: str, size: float, bold: bool = False, bullet: bool = False):
        font = self.bold if bold else self.regular
        leading = size * 1.35
        left = self.margin + (12 if bullet else 0)
        for index, line in enumerate(self._wrap(text, font, size, self.page.rect.width - self.margin - left)):
            if self.y + leading > self.page.rect.height - self.margin:
                self._new_page()
            writer = fitz.TextWriter(self.page.rect)
            if bullet and index == 0:
                writer.append((self.margin, self.y + size), "•", font=font, fontsize=size)
            writer.append((left, self.y + size), line, font=font, fontsize=size)
            writer.write_text(self.page)
            self.y += leading

    def space(self, points: float):
        if self.y > self.margin:
            self.y += points

    def finish(self) -> bytes:
        self.doc.subset_fonts()
        pdf_bytes = self.doc.tobytes(garbage=3, deflate=True)
        self.doc.close()
        return pdf_bytes


class PDFGenerator:
    """Service for generating PDF documents"""

    def __init__(self):
        self.font_size_title = 16
        self.font_size_heading = 12
        self.font_size_body = 10.5
        self.margin = 50

    def generate_resume_pdf(self, resume_text: str) -> bytes:
        """
        Generate a professional resume PDF

        Args:
            resume_text: The resume content as text

        Returns:
            PDF content as bytes
        """
        page = _Page(self.margin)
        first = True
        for line in resume_text.split("\n"):
            text = line.strip()
            if not text:
                page.space(6)
            elif first:
                page.write(text, self.font_size_title if len(text) < 50 else self.font_size_body, bold=len(text) < 50)
                first = False
            elif _BULLET.match(line):
                page.write(_BULLET.sub("", line), self.font_size_body, bullet=True)
            elif _SECTION.match(text) or (text.isupper() and len(text) < 50):
                page.space(8)
                page.write(text, self.font_size_heading, bold=True)
                page.space(2)
            else:
                page.write(text, self.font_size_body)
        return page.finish()

    def generate_cover_letter_pdf(self, cover_letter_text: str) -> bytes:
        """
        Generate a professional cover letter PDF

        Args:
            cover_letter_text: The cover letter content as text

        Returns:
            PDF content as bytes
        """
        page = _Page(self.margin)
        page.write(datetime.now().strftime("%B %d, %Y"), self.font_size_body)
        page.space(16)
        for line in cover_letter_text.split("\n"):
            if line.strip():
                page.write(line.strip(), self.font_size_body)
            else:
                page.space(10)
        return page.finish()
