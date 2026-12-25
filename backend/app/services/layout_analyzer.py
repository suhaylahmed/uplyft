"""
Layout analyzer service for custom template mimicry
Uses OpenAI Vision to analyze uploaded images/PDFs for layout structure
"""

import io
import base64
from typing import Dict, List, Optional, Tuple

import fitz  # PyMuPDF
from PIL import Image
import time
import re

from app.config import get_settings
from app.schemas.models import LayoutAnalysis, ResumeSection, ConvertedResume


class LayoutAnalyzer:
    """
    Service for analyzing layout structure from uploaded templates
    Uses OpenAI Vision for AI-powered layout detection
    """

    def __init__(self):
        self.settings = get_settings()
        self.use_vision = False
        self.client = None
        self.model_name = self.settings.openai_model

        if self.settings.openai_api_key:
            try:
                from openai import AsyncOpenAI

                self._openai_client = AsyncOpenAI(api_key=self.settings.openai_api_key)
                self.use_vision = True
                self.provider = "openai"
            except Exception as e:
                print(f"OpenAI vision init failed: {e}")

    async def analyze_template(
        self, file_content: bytes, filename: str
    ) -> LayoutAnalysis:
        """
        Analyze a template file and extract layout structure

        Args:
            file_content: Binary content of the template file
            filename: Original filename with extension

        Returns:
            LayoutAnalysis with detected structure
        """
        file_ext = filename.lower().split(".")[-1]

        # Convert to image format for Vision API
        if file_ext in ["jpg", "jpeg", "png"]:
            image_data = file_content
        elif file_ext == "pdf":
            image_data = self._pdf_to_image(file_content)
        elif file_ext == "docx":
            # For DOCX, we'll analyze the text structure instead
            return self._analyze_docx_structure(file_content)
        else:
            raise ValueError(f"Unsupported template format: {file_ext}")

        # Analyze with Vision API
        return await self._analyze_with_vision(image_data)

    def _pdf_to_image(self, pdf_content: bytes) -> bytes:
        """Convert first page of PDF to image"""
        doc = fitz.open(stream=pdf_content, filetype="pdf")
        page = doc[0]

        # Render page to image with high resolution
        mat = fitz.Matrix(2.0, 2.0)  # 2x scale for better quality
        pix = page.get_pixmap(matrix=mat)

        # Convert to PNG bytes
        img_bytes = pix.tobytes("png")
        doc.close()

        return img_bytes

    async def _analyze_with_vision(self, image_data: bytes) -> LayoutAnalysis:
        """Use OpenAI Vision or Gemini Vision to analyze layout from image"""

        if not self.use_vision:
            return LayoutAnalysis(
                section_order=[
                    "personal_info",
                    "summary",
                    "experience",
                    "education",
                    "skills",
                ],
                typography={
                    "font_family": "Arial",
                    "body_size_pt": 10,
                    "heading_size_pt": 11,
                },
                spacing={"section_spacing_pt": 12, "margin_in": 0.75},
                alignment="left",
                columns=1,
                style_notes=["Vision analysis unavailable, using defaults"],
            )

        prompt = """You are a professional resume template replication engine. Your goal is to extract a PRECISE, HIGH-FIDELITY style guide from this resume template image.

CRITICAL: This is a template CLONING task. Accuracy > creativity. Any mismatch is a bug.

Analyze the template with EXTREME PRECISION and extract:

1) TYPOGRAPHY (identify exact values):
- Font families (look for: Garamond, Times New Roman, Arial, Helvetica, Calibri, Georgia, Cambria, Lato, Roboto, Open Sans, etc.)
- Font sizes in points for: name (typically 18-28pt), headings (10-14pt), body (9-11pt), dates
- Font weights: bold, semibold, normal, light
- Text transforms: uppercase, capitalize, normal
- Letter spacing: normal, tight, wide

2) LAYOUT MEASUREMENTS:
- Page margins (estimate in inches: 0.5, 0.75, 1.0)
- Number of columns (1 or 2)
- If 2 columns: left column width percentage (25-40%)
- Section spacing (tight=6pt, normal=12pt, loose=18pt)
- Bullet indentation

3) COLORS (provide hex values):
- Primary text color (usually #000000 or #333333)
- Secondary/muted text color (dates, subtitles)
- Heading text color
- Accent color (links, highlights)
- Divider line color
- Background color

4) DIVIDERS/RULES:
- Type: solid line, double line, dotted, none
- Thickness: thin (0.5pt), normal (1pt), thick (2pt)
- Full width or partial

5) COMPONENT STRUCTURE:
- Header/name alignment: left, center, right
- Contact info layout: single line with separators, stacked, two-column
- Experience: company first or title first, date position (right-aligned, left, inline)
- Skills: inline with commas, bulleted list, multi-column

6) SECTION ORDER (list exactly as they appear)

CRITICAL: Return ONLY valid JSON. No markdown, no code blocks.

Return this EXACT JSON structure with your analysis:

{
  "section_order": ["personal_info", "summary", "experience", "education", "skills"],
  "typography": {
    "font_family": "Garamond",
    "fallback": "serif",
    "name_size_pt": 24,
    "name_weight": "bold",
    "name_case": "normal",
    "heading_size_pt": 11,
    "heading_weight": "bold",
    "heading_case": "uppercase",
    "heading_letter_spacing": "1px",
    "subheading_size_pt": 10,
    "subheading_weight": "bold",
    "body_size_pt": 10,
    "body_line_height": 1.3,
    "date_size_pt": 10,
    "date_style": "italic"
  },
  "layout": {
    "margin_in": 0.75,
    "columns": 1,
    "left_column_pct": 30,
    "section_spacing_pt": 12,
    "bullet_indent_in": 0.25,
    "bullet_style": "disc"
  },
  "colors": {
    "primary_text": "#000000",
    "secondary_text": "#666666",
    "heading_text": "#000000",
    "accent": "#0066CC",
    "divider": "#CCCCCC",
    "background": "#FFFFFF"
  },
  "dividers": {
    "type": "line",
    "thickness_pt": 1,
    "full_width": true
  },
  "components": {
    "header_alignment": "center",
    "contact_layout": "inline",
    "contact_separator": "|",
    "date_position": "right",
    "company_first": true,
    "skills_layout": "inline"
  },
  "quality_notes": [
    "Identified Garamond or similar serif font",
    "Centered header with name in bold",
    "Section headers are uppercase with underline"
  ]
}

Analyze the image CAREFULLY. Be PRECISE with measurements. If unsure, use your best estimate based on visual proportions.

Return ONLY the JSON object."""

        try:
            if self.provider == "openai":
                return await self._analyze_with_openai_vision(image_data, prompt)
            else:
                raise ValueError("Vision analysis requires OpenAI API key")
        except Exception as e:
            print(f"Vision analysis error: {e}")
            return LayoutAnalysis(
                section_order=[
                    "personal_info",
                    "summary",
                    "experience",
                    "education",
                    "skills",
                ],
                typography={
                    "font_family": "Arial",
                    "body_size_pt": 10,
                    "heading_size_pt": 11,
                },
                spacing={"section_spacing_pt": 12, "margin_in": 0.75},
                alignment="left",
                columns=1,
                style_notes=["Layout analysis failed, using defaults"],
            )

    async def _analyze_with_openai_vision(
        self, image_data: bytes, prompt: str
    ) -> LayoutAnalysis:
        """Use OpenAI Vision to analyze layout"""
        import base64

        try:
            image_b64 = base64.b64encode(image_data).decode()
            response = await self._openai_client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_b64}"
                                },
                            },
                        ],
                    }
                ],
                reasoning_effort="none",
                max_completion_tokens=4000,
                temperature=0.0,
            )
            result_text = response.choices[0].message.content.strip()

            if result_text.startswith("```"):
                result_text = result_text.split("```")[1]
                if result_text.startswith("json"):
                    result_text = result_text[4:]
                result_text = result_text.strip()

            import json

            result = json.loads(result_text)
            return self._parse_layout_result(result)

        except Exception as e:
            print(f"OpenAI Vision error: {e}")
            raise

    def _parse_layout_result(self, result: dict) -> LayoutAnalysis:
        """Parse the layout result into LayoutAnalysis format"""
        typography = result.get("typography", {})
        layout = result.get("layout", {})
        colors = result.get("colors", {})
        dividers = result.get("dividers", {})
        components = result.get("components", {})

        enriched_typography = {
            "font_family": typography.get("font_family", "Arial"),
            "fallback": typography.get("fallback", "sans-serif"),
            "name_size_pt": typography.get("name_size_pt", 24),
            "name_weight": typography.get("name_weight", "bold"),
            "name_case": typography.get("name_case", "normal"),
            "heading_size_pt": typography.get("heading_size_pt", 11),
            "heading_weight": typography.get("heading_weight", "bold"),
            "heading_case": typography.get("heading_case", "uppercase"),
            "heading_letter_spacing": typography.get(
                "heading_letter_spacing", "normal"
            ),
            "subheading_size_pt": typography.get("subheading_size_pt", 10),
            "subheading_weight": typography.get("subheading_weight", "bold"),
            "body_size_pt": typography.get("body_size_pt", 10),
            "body_line_height": typography.get("body_line_height", 1.4),
            "date_size_pt": typography.get("date_size_pt", 10),
            "date_style": typography.get("date_style", "normal"),
        }

        enriched_spacing = {
            "margin_in": layout.get("margin_in", 0.75),
            "section_spacing_pt": layout.get("section_spacing_pt", 12),
            "bullet_indent_in": layout.get("bullet_indent_in", 0.25),
            "bullet_style": layout.get("bullet_style", "disc"),
            "colors": colors,
            "dividers": dividers,
            "components": components,
        }

        return LayoutAnalysis(
            section_order=result.get("section_order", []),
            typography=enriched_typography,
            spacing=enriched_spacing,
            alignment=components.get("header_alignment", "left"),
            columns=layout.get("columns", 1),
            style_notes=result.get("quality_notes", []),
        )

    def _analyze_docx_structure(self, docx_content: bytes) -> LayoutAnalysis:
        """Analyze structure from DOCX file"""
        from docx import Document

        doc = Document(io.BytesIO(docx_content))

        # Extract section headers and structure
        sections_found = []
        section_keywords = {
            "personal": "personal_info",
            "contact": "personal_info",
            "summary": "summary",
            "objective": "objective",
            "experience": "experience",
            "work": "experience",
            "employment": "experience",
            "education": "education",
            "academic": "education",
            "skills": "skills",
            "technical": "skills",
            "projects": "projects",
            "certifications": "certifications",
            "certificates": "certifications",
            "publications": "publications",
            "languages": "languages",
        }

        for para in doc.paragraphs:
            text_lower = para.text.lower().strip()
            for keyword, section_type in section_keywords.items():
                if keyword in text_lower and len(text_lower) < 30:
                    if section_type not in sections_found:
                        sections_found.append(section_type)
                    break

        # Analyze font usage
        fonts_used = set()
        for para in doc.paragraphs:
            for run in para.runs:
                if run.font.name:
                    fonts_used.add(run.font.name)

        primary_font = list(fonts_used)[0] if fonts_used else "Calibri"

        return LayoutAnalysis(
            section_order=sections_found
            if sections_found
            else ["personal_info", "experience", "education", "skills"],
            typography={"header_font": primary_font, "body_font": primary_font},
            spacing={"section_gap": "medium", "margins": "normal"},
            alignment="left",
            columns=1,
            style_notes=["Analyzed from DOCX structure"],
        )

    def apply_layout_to_resume(
        self, sections: List[ResumeSection], layout: LayoutAnalysis, raw_text: str = ""
    ) -> ConvertedResume:
        """
        Apply analyzed layout to resume sections

        Args:
            sections: Parsed resume sections
            layout: Analyzed layout from template
            raw_text: Original raw text

        Returns:
            ConvertedResume formatted according to layout
        """
        # Create section map
        section_map = {s.section_type: s for s in sections}

        # Order sections according to layout
        ordered_sections = []
        for section_type in layout.section_order:
            if section_type in section_map:
                ordered_sections.append(section_map[section_type])

        # Add remaining sections
        for section in sections:
            if section not in ordered_sections:
                ordered_sections.append(section)

        # Format content
        formatted_parts = []
        for section in ordered_sections:
            formatted_parts.append(self._format_section_with_layout(section, layout))

        formatted_content = "\n\n".join(formatted_parts)

        # Generate HTML preview with layout styles
        preview_html = self._generate_layout_preview(ordered_sections, layout)

        return ConvertedResume(
            formatted_content=formatted_content,
            template_id="custom",
            sections=ordered_sections,
            preview_html=preview_html,
        )

    def _format_section_with_layout(
        self, section: ResumeSection, layout: LayoutAnalysis
    ) -> str:
        """Format a section according to the analyzed layout"""
        header = section.section_type.replace("_", " ").upper()

        if section.section_type == "personal_info":
            if layout.alignment == "center":
                lines = section.content.strip().split("\n")
                return "\n".join(line.center(60) for line in lines)
            return section.content

        return f"{header}\n{section.content}"

    def _generate_layout_preview(
        self, sections: List[ResumeSection], layout: LayoutAnalysis
    ) -> str:
        """Generate HTML preview with HIGH-FIDELITY pixel-perfect styling"""

        # Extract detailed typography
        typo = layout.typography
        font_family = typo.get("font_family", "Arial")
        fallback = typo.get("fallback", "sans-serif")
        name_size = typo.get("name_size_pt", 24)
        name_weight = typo.get("name_weight", "bold")
        name_case = typo.get("name_case", "normal")
        heading_size = typo.get("heading_size_pt", 11)
        heading_weight = typo.get("heading_weight", "bold")
        heading_case = typo.get("heading_case", "uppercase")
        heading_letter_spacing = typo.get("heading_letter_spacing", "normal")
        subheading_size = typo.get("subheading_size_pt", 10)
        subheading_weight = typo.get("subheading_weight", "bold")
        body_size = typo.get("body_size_pt", 10)
        body_line_height = typo.get("body_line_height", 1.4)
        date_size = typo.get("date_size_pt", 10)
        date_style = typo.get("date_style", "normal")

        # Extract spacing/layout
        spacing = layout.spacing
        margin_in = spacing.get("margin_in", 0.75)
        section_spacing = spacing.get("section_spacing_pt", 12)
        bullet_indent = spacing.get("bullet_indent_in", 0.25)
        bullet_style = spacing.get("bullet_style", "disc")

        # Extract colors
        colors = spacing.get("colors", {})
        primary_text = colors.get("primary_text", "#000000")
        secondary_text = colors.get("secondary_text", "#666666")
        heading_text = colors.get("heading_text", "#000000")
        accent = colors.get("accent", "#0066CC")
        divider_color = colors.get("divider", "#CCCCCC")
        background = colors.get("background", "#FFFFFF")

        # Extract divider styles
        dividers = spacing.get("dividers", {})
        divider_type = dividers.get("type", "line")
        divider_thickness = dividers.get("thickness_pt", 1)

        # Extract component structure
        components = spacing.get("components", {})
        header_alignment = components.get("header_alignment", layout.alignment)
        contact_separator = components.get("contact_separator", "|")
        date_position = components.get("date_position", "right")

        columns = layout.columns

        # Build pixel-perfect CSS
        css = f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family={font_family.replace(" ", "+")}:wght@400;600;700&display=swap');
            
            .hifi-resume {{
                font-family: '{font_family}', {fallback};
                font-size: {body_size}pt;
                line-height: {body_line_height};
                color: {primary_text};
                background: {background};
                padding: {margin_in}in;
                max-width: 8.5in;
                margin: 0 auto;
                box-sizing: border-box;
            }}
            
            .hifi-resume .name {{
                font-size: {name_size}pt;
                font-weight: {name_weight};
                text-transform: {name_case};
                text-align: {header_alignment};
                color: {primary_text};
                margin-bottom: 4pt;
            }}
            
            .hifi-resume .contact {{
                text-align: {header_alignment};
                color: {secondary_text};
                font-size: {body_size}pt;
                margin-bottom: {section_spacing}pt;
            }}
            
            .hifi-resume .section {{
                margin-bottom: {section_spacing}pt;
            }}
            
            .hifi-resume .section-header {{
                font-size: {heading_size}pt;
                font-weight: {heading_weight};
                text-transform: {heading_case};
                letter-spacing: {heading_letter_spacing};
                color: {heading_text};
                border-bottom: {divider_thickness}pt solid {divider_color};
                padding-bottom: 3pt;
                margin-bottom: 6pt;
            }}
            
            .hifi-resume .entry {{
                margin-bottom: 8pt;
            }}
            
            .hifi-resume .entry-header {{
                display: flex;
                justify-content: space-between;
                align-items: baseline;
            }}
            
            .hifi-resume .entry-title {{
                font-size: {subheading_size}pt;
                font-weight: {subheading_weight};
            }}
            
            .hifi-resume .entry-date {{
                font-size: {date_size}pt;
                font-style: {date_style};
                color: {secondary_text};
            }}
            
            .hifi-resume .entry-subtitle {{
                color: {secondary_text};
                font-size: {body_size}pt;
            }}
            
            .hifi-resume ul {{
                margin: 4pt 0;
                padding-left: {bullet_indent}in;
                list-style-type: {bullet_style};
            }}
            
            .hifi-resume li {{
                margin-bottom: 2pt;
            }}
            
            .hifi-resume a {{
                color: {accent};
                text-decoration: none;
            }}
        </style>
        """

        if columns == 2:
            left_col_pct = (
                spacing.get("left_column_pct", 30) if isinstance(spacing, dict) else 30
            )
            css += f"""
            <style>
                .hifi-resume {{
                    display: grid;
                    grid-template-columns: {left_col_pct}% 1fr;
                    gap: 0.25in;
                }}
                .hifi-resume .sidebar {{
                    background: {colors.get("sidebar_bg", "#F5F5F5")};
                    padding: 0.15in;
                }}
            </style>
            """

        # Build HTML with proper structure
        html_parts = [css, '<div class="hifi-resume">']

        for section in sections:
            content_lines = section.content.strip().split("\n")

            if section.section_type == "personal_info":
                # Parse name and contact from personal info
                if content_lines:
                    name = content_lines[0]
                    contact = (
                        f" {contact_separator} ".join(content_lines[1:])
                        if len(content_lines) > 1
                        else ""
                    )
                    html_parts.append(f'<div class="name">{name}</div>')
                    if contact:
                        html_parts.append(f'<div class="contact">{contact}</div>')
            else:
                header = section.section_type.replace("_", " ").upper()
                content_html = self._format_section_content_hifi(
                    section.content, section.section_type
                )
                html_parts.append(f"""
                    <div class="section">
                        <div class="section-header">{header}</div>
                        <div class="section-content">{content_html}</div>
                    </div>
                """)

        html_parts.append("</div>")

        return "\n".join(html_parts)

    def _format_section_content_hifi(self, content: str, section_type: str) -> str:
        """Format section content with proper structure for experience/education"""
        lines = content.strip().split("\n")

        if section_type in ["experience", "education", "projects"]:
            # Try to parse structured entries
            html = ""
            current_entry = []

            for line in lines:
                line = line.strip()
                if not line:
                    if current_entry:
                        html += self._format_entry(current_entry)
                        current_entry = []
                else:
                    current_entry.append(line)

            if current_entry:
                html += self._format_entry(current_entry)

            return html if html else content.replace("\n", "<br>")

        elif section_type == "skills":
            # Format as inline or bullets
            return content.replace("\n", "<br>")

        else:
            return content.replace("\n", "<br>")

    def _format_entry(self, lines: List[str]) -> str:
        """Format a single experience/education entry"""
        if not lines:
            return ""

        # First line is typically title/company, maybe with date
        title_line = lines[0]
        subtitle = (
            lines[1]
            if len(lines) > 1 and not lines[1].startswith(("•", "-", "*"))
            else ""
        )

        # Check for date pattern in title
        import re

        date_pattern = r"(\d{4}|\w+\s+\d{4}|Present|Current)"
        date_match = re.search(f"{date_pattern}\\s*[-–—]\\s*{date_pattern}", title_line)

        if date_match:
            date = date_match.group(0)
            title = title_line.replace(date, "").strip(" -–—|")
        else:
            date = ""
            title = title_line

        # Build entry HTML
        html = '<div class="entry">'
        html += '<div class="entry-header">'
        html += f'<span class="entry-title">{title}</span>'
        if date:
            html += f'<span class="entry-date">{date}</span>'
        html += "</div>"

        if subtitle:
            html += f'<div class="entry-subtitle">{subtitle}</div>'

        # Process bullets
        bullets = [l for l in lines[2:] if l.startswith(("•", "-", "*"))]
        if bullets:
            html += "<ul>"
            for bullet in bullets:
                bullet_text = bullet.lstrip("•-* ")
                html += f"<li>{bullet_text}</li>"
            html += "</ul>"

        html += "</div>"
        return html
