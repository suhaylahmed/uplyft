"""
PDF generation service for resume and cover letter
"""

import fitz  # PyMuPDF
from datetime import datetime
from typing import Tuple


class PDFGenerator:
    """Service for generating PDF documents"""
    
    def __init__(self):
        self.font_size_title = 14
        self.font_size_heading = 12
        self.font_size_body = 11
        self.margin = 50
        self.line_spacing = 1.5
    
    def generate_resume_pdf(self, resume_text: str) -> bytes:
        """
        Generate a professional resume PDF
        
        Args:
            resume_text: The resume content as text
            
        Returns:
            PDF content as bytes
        """
        doc = fitz.open()
        page = doc.new_page()
        
        # Title styling
        y_position = self.margin
        
        # Process text and add to PDF with formatting
        lines = resume_text.split('\n')
        
        for line in lines:
            if not line.strip():
                y_position += 8
                continue
            
            # Determine font size based on content
            if line.isupper() and len(line) < 50:
                # Likely a section header or name
                if y_position == self.margin:
                    # Name/title at top
                    font_size = self.font_size_title
                else:
                    # Section headers
                    font_size = self.font_size_heading
                y_position += 4
            else:
                font_size = self.font_size_body
            
            # Add text to page
            try:
                page.insert_text(
                    (self.margin, y_position),
                    line[:100],  # Limit line length
                    fontsize=font_size,
                    fontname="helv"
                )
                y_position += 6 * self.line_spacing
                
                # New page if needed
                if y_position > 750:
                    page = doc.new_page()
                    y_position = self.margin
            except Exception:
                continue
        
        # Get PDF bytes using write method correctly
        pdf_bytes = doc.write()
        doc.close()
        
        return pdf_bytes
    
    def generate_cover_letter_pdf(self, cover_letter_text: str) -> bytes:
        """
        Generate a professional cover letter PDF
        
        Args:
            cover_letter_text: The cover letter content as text
            
        Returns:
            PDF content as bytes
        """
        doc = fitz.open()
        page = doc.new_page()
        
        # Add date at top
        y_position = self.margin
        today = datetime.now().strftime("%B %d, %Y")
        page.insert_text(
            (self.margin, y_position),
            today,
            fontsize=self.font_size_body,
            fontname="helv"
        )
        y_position += 30
        
        # Process cover letter text
        lines = cover_letter_text.split('\n')
        
        for line in lines:
            if not line.strip():
                y_position += 12
                continue
            
            # Determine font size
            if line.startswith('Dear ') or line.startswith('Sincerely'):
                font_size = self.font_size_body
            else:
                font_size = self.font_size_body
            
            # Add text - handle long lines
            if len(line) > 100:
                # Word wrap for long lines
                words = line.split()
                current_line = ""
                for word in words:
                    if len(current_line) + len(word) + 1 <= 100:
                        current_line += word + " "
                    else:
                        if current_line:
                            page.insert_text(
                                (self.margin, y_position),
                                current_line.strip(),
                                fontsize=font_size,
                                fontname="helv"
                            )
                            y_position += 6 * self.line_spacing
                        current_line = word + " "
                
                if current_line:
                    page.insert_text(
                        (self.margin, y_position),
                        current_line.strip(),
                        fontsize=font_size,
                        fontname="helv"
                    )
                    y_position += 6 * self.line_spacing
            else:
                page.insert_text(
                    (self.margin, y_position),
                    line,
                    fontsize=font_size,
                    fontname="helv"
                )
                y_position += 6 * self.line_spacing
            
            # New page if needed
            if y_position > 750:
                page = doc.new_page()
                y_position = self.margin
        
        # Get PDF bytes using write method correctly
        pdf_bytes = doc.write()
        doc.close()
        
        return pdf_bytes
