"""
Resume export service for multiple formats
Handles PDF, DOCX, JPG, PNG, and LaTeX export
"""

import io
import tempfile
from typing import Tuple
from datetime import datetime

import fitz  # PyMuPDF
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image

from app.schemas.models import ExportFormat, ResumeSection


class ResumeExporter:
    """Service for exporting resumes to various formats"""
    
    def __init__(self):
        self.margin = 50
        self.font_size_title = 14
        self.font_size_heading = 12
        self.font_size_body = 11
    
    def export(
        self,
        content: str,
        format: ExportFormat,
        template_id: str = None
    ) -> Tuple[bytes, str]:
        """
        Export resume content to specified format
        
        Args:
            content: Resume text content
            format: Target export format
            template_id: Optional template ID for styling
            
        Returns:
            Tuple of (file_bytes, suggested_filename)
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == ExportFormat.PDF:
            return self._export_pdf(content, template_id), f"resume_{timestamp}.pdf"
        elif format == ExportFormat.DOCX:
            return self._export_docx(content, template_id), f"resume_{timestamp}.docx"
        elif format == ExportFormat.JPG:
            return self._export_image(content, "jpg", template_id), f"resume_{timestamp}.jpg"
        elif format == ExportFormat.PNG:
            return self._export_image(content, "png", template_id), f"resume_{timestamp}.png"
        elif format == ExportFormat.LATEX:
            return self._export_latex(content, template_id), f"resume_{timestamp}.tex"
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def _export_pdf(self, content: str, template_id: str = None) -> bytes:
        """Export to PDF using PyMuPDF"""
        doc = fitz.open()
        page = doc.new_page()
        
        y_position = self.margin
        lines = content.split('\n')
        
        for line in lines:
            if not line.strip():
                y_position += 8
                continue
            
            # Determine font size based on content
            if line.isupper() and len(line) < 50:
                if y_position == self.margin:
                    font_size = self.font_size_title
                else:
                    font_size = self.font_size_heading
                y_position += 4
            else:
                font_size = self.font_size_body
            
            # Handle long lines - wrap text
            max_chars = 85
            if len(line) > max_chars:
                words = line.split()
                current_line = ""
                for word in words:
                    if len(current_line) + len(word) + 1 <= max_chars:
                        current_line += word + " "
                    else:
                        if current_line:
                            try:
                                page.insert_text(
                                    (self.margin, y_position),
                                    current_line.strip(),
                                    fontsize=font_size,
                                    fontname="helv"
                                )
                                y_position += font_size * 1.5
                            except Exception:
                                pass
                        current_line = word + " "
                
                if current_line:
                    try:
                        page.insert_text(
                            (self.margin, y_position),
                            current_line.strip(),
                            fontsize=font_size,
                            fontname="helv"
                        )
                        y_position += font_size * 1.5
                    except Exception:
                        pass
            else:
                try:
                    page.insert_text(
                        (self.margin, y_position),
                        line[:100],
                        fontsize=font_size,
                        fontname="helv"
                    )
                    y_position += font_size * 1.5
                except Exception:
                    continue
            
            # New page if needed
            if y_position > 750:
                page = doc.new_page()
                y_position = self.margin
        
        pdf_bytes = doc.write()
        doc.close()
        
        return pdf_bytes
    
    def _export_docx(self, content: str, template_id: str = None) -> bytes:
        """Export to DOCX using python-docx"""
        doc = Document()
        
        # Set margins
        sections = doc.sections
        for section in sections:
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)
            section.top_margin = Inches(0.75)
            section.bottom_margin = Inches(0.75)
        
        lines = content.split('\n')
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                doc.add_paragraph()
                continue
            
            para = doc.add_paragraph()
            
            # Style based on content
            if stripped.isupper() and len(stripped) < 50:
                # Section header
                run = para.add_run(stripped)
                run.bold = True
                run.font.size = Pt(12)
                para.space_after = Pt(6)
            elif stripped.startswith(("•", "-", "→", "–", "▪")):
                # Bullet point
                run = para.add_run(stripped)
                run.font.size = Pt(11)
                para.paragraph_format.left_indent = Inches(0.25)
            else:
                run = para.add_run(stripped)
                run.font.size = Pt(11)
        
        # Save to bytes
        output = io.BytesIO()
        doc.save(output)
        output.seek(0)
        
        return output.read()
    
    def _export_image(self, content: str, format: str, template_id: str = None) -> bytes:
        """Export to image (JPG/PNG) by rendering PDF first"""
        # First create PDF
        pdf_bytes = self._export_pdf(content, template_id)
        
        # Convert PDF to image
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        # Render each page and combine
        images = []
        for page in doc:
            mat = fitz.Matrix(2.0, 2.0)  # 2x scale for quality
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(img)
        
        doc.close()
        
        if not images:
            raise ValueError("No pages to export")
        
        # For multi-page, combine vertically
        if len(images) > 1:
            total_height = sum(img.height for img in images)
            max_width = max(img.width for img in images)
            combined = Image.new('RGB', (max_width, total_height), 'white')
            
            y_offset = 0
            for img in images:
                combined.paste(img, (0, y_offset))
                y_offset += img.height
            
            final_image = combined
        else:
            final_image = images[0]
        
        # Save to bytes
        output = io.BytesIO()
        if format.lower() == 'jpg':
            final_image.save(output, format='JPEG', quality=95)
        else:
            final_image.save(output, format='PNG')
        
        output.seek(0)
        return output.read()
    
    def _export_latex(self, content: str, template_id: str = None) -> bytes:
        """Export to LaTeX format"""
        
        # LaTeX document structure
        latex_template = r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{geometry}
\usepackage{enumitem}
\usepackage{hyperref}
\usepackage{titlesec}

\geometry{margin=1in}
\setlength{\parindent}{0pt}
\setlength{\parskip}{6pt}

\titleformat{\section}{\large\bfseries\uppercase}{}{0em}{}[\titlerule]
\titlespacing*{\section}{0pt}{12pt}{6pt}

\begin{document}

%s

\end{document}
"""
        
        # Convert content to LaTeX
        latex_content = self._content_to_latex(content)
        
        full_document = latex_template % latex_content
        
        return full_document.encode('utf-8')
    
    def _content_to_latex(self, content: str) -> str:
        """Convert plain text content to LaTeX format"""
        lines = content.split('\n')
        latex_lines = []
        in_itemize = False
        
        for line in lines:
            stripped = line.strip()
            
            if not stripped:
                if in_itemize:
                    latex_lines.append(r"\end{itemize}")
                    in_itemize = False
                latex_lines.append("")
                continue
            
            # Escape LaTeX special characters
            escaped = self._escape_latex(stripped)
            
            if stripped.isupper() and len(stripped) < 50:
                # Section header
                if in_itemize:
                    latex_lines.append(r"\end{itemize}")
                    in_itemize = False
                latex_lines.append(f"\\section{{{escaped}}}")
            elif stripped.startswith(("•", "-", "→", "–", "▪", "*")):
                # Bullet point
                if not in_itemize:
                    latex_lines.append(r"\begin{itemize}[leftmargin=*]")
                    in_itemize = True
                bullet_content = escaped[1:].strip() if len(escaped) > 1 else ""
                latex_lines.append(f"  \\item {bullet_content}")
            else:
                if in_itemize:
                    latex_lines.append(r"\end{itemize}")
                    in_itemize = False
                latex_lines.append(escaped)
        
        if in_itemize:
            latex_lines.append(r"\end{itemize}")
        
        return "\n".join(latex_lines)
    
    def _escape_latex(self, text: str) -> str:
        """Escape special LaTeX characters"""
        replacements = [
            ('\\', r'\textbackslash{}'),
            ('&', r'\&'),
            ('%', r'\%'),
            ('$', r'\$'),
            ('#', r'\#'),
            ('_', r'\_'),
            ('{', r'\{'),
            ('}', r'\}'),
            ('~', r'\textasciitilde{}'),
            ('^', r'\textasciicircum{}'),
        ]
        
        for char, replacement in replacements:
            text = text.replace(char, replacement)
        
        return text
