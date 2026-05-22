"""
Template converter service for standard resume templates
Handles conversion to Harvard, MIT, Stanford, and AltaCV formats
"""

from typing import Dict, List, Optional
from app.schemas.models import ResumeSection, ConvertedResume


# Template definitions with section order and styling guidelines
TEMPLATES = {
    "harvard": {
        "name": "Harvard Resume Format",
        "description": "Classic professional format emphasizing education and experience with clean, traditional styling",
        "section_order": ["personal_info", "education", "experience", "skills", "projects", "certifications", "publications"],
        "style": {
            "header_style": "centered",
            "font_family": "Times New Roman",
            "section_separator": "line",
            "bullet_style": "circle",
            "date_position": "right",
            "emphasis": "education_first"
        }
    },
    "mit": {
        "name": "MIT Resume Format",
        "description": "Technical-focused format with emphasis on projects and technical skills",
        "section_order": ["personal_info", "education", "skills", "experience", "projects", "publications", "certifications"],
        "style": {
            "header_style": "left-aligned",
            "font_family": "Arial",
            "section_separator": "bold_header",
            "bullet_style": "dash",
            "date_position": "right",
            "emphasis": "technical_skills"
        }
    },
    "stanford": {
        "name": "Stanford Resume Format",
        "description": "Modern professional format balancing experience and achievements",
        "section_order": ["personal_info", "summary", "experience", "education", "skills", "projects", "certifications"],
        "style": {
            "header_style": "left-aligned",
            "font_family": "Helvetica",
            "section_separator": "thin_line",
            "bullet_style": "square",
            "date_position": "inline",
            "emphasis": "experience_first"
        }
    },
    "altacv": {
        "name": "AltaCV Modern Template",
        "description": "Modern two-column LaTeX-style template with sidebar for skills and contact",
        "section_order": ["personal_info", "summary", "experience", "projects", "education", "skills", "certifications"],
        "style": {
            "header_style": "sidebar",
            "font_family": "Lato",
            "section_separator": "colored_bar",
            "bullet_style": "arrow",
            "date_position": "left",
            "emphasis": "visual",
            "columns": 2,
            "sidebar_sections": ["personal_info", "skills", "certifications"]
        }
    }
}


class TemplateConverter:
    """Service for converting resumes to standard template formats"""
    
    def __init__(self):
        self.templates = TEMPLATES
    
    def get_available_templates(self) -> List[Dict]:
        """Return list of available templates with metadata"""
        return [
            {
                "id": template_id,
                "name": template["name"],
                "description": template["description"],
                "preview_url": f"/static/templates/{template_id}_preview.png"
            }
            for template_id, template in self.templates.items()
        ]
    
    def get_template(self, template_id: str) -> Optional[Dict]:
        """Get template configuration by ID"""
        return self.templates.get(template_id)
    
    def convert_to_template(
        self,
        sections: List[ResumeSection],
        template_id: str,
        raw_text: str = ""
    ) -> ConvertedResume:
        """
        Convert parsed resume sections to a specific template format
        
        Args:
            sections: List of parsed resume sections
            template_id: Target template identifier
            raw_text: Original raw text for fallback
            
        Returns:
            ConvertedResume with formatted content
        """
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Unknown template: {template_id}")
        
        # Create a map of sections by type for easy lookup
        section_map = {s.section_type: s for s in sections}
        
        # Build formatted content according to template section order
        formatted_parts = []
        ordered_sections = []
        
        for section_type in template["section_order"]:
            if section_type in section_map:
                section = section_map[section_type]
                formatted_part = self._format_section(
                    section, 
                    template["style"],
                    section_type
                )
                formatted_parts.append(formatted_part)
                ordered_sections.append(section)
        
        # Add any remaining sections not in template order
        for section in sections:
            if section.section_type not in template["section_order"]:
                formatted_part = self._format_section(
                    section,
                    template["style"],
                    section.section_type
                )
                formatted_parts.append(formatted_part)
                ordered_sections.append(section)
        
        formatted_content = "\n\n".join(formatted_parts)
        
        # Generate HTML preview
        preview_html = self._generate_html_preview(
            ordered_sections,
            template["style"],
            template_id
        )
        
        return ConvertedResume(
            formatted_content=formatted_content,
            template_id=template_id,
            sections=ordered_sections,
            preview_html=preview_html
        )
    
    def _format_section(
        self,
        section: ResumeSection,
        style: Dict,
        section_type: str
    ) -> str:
        """Format a single section according to template style"""
        
        # Section header formatting
        header = self._get_section_header(section_type)
        separator = self._get_separator(style.get("section_separator", "line"))
        
        # Format content based on section type
        if section_type == "personal_info":
            return self._format_personal_info(section, style)
        elif section_type == "summary":
            return f"{header}\n{separator}\n{section.content}"
        elif section_type in ["experience", "education", "projects"]:
            return self._format_list_section(section, header, separator, style)
        elif section_type == "skills":
            return self._format_skills(section, header, separator, style)
        else:
            return f"{header}\n{separator}\n{section.content}"
    
    def _get_section_header(self, section_type: str) -> str:
        """Get formatted section header name"""
        headers = {
            "personal_info": "",
            "summary": "PROFESSIONAL SUMMARY",
            "experience": "PROFESSIONAL EXPERIENCE",
            "education": "EDUCATION",
            "skills": "SKILLS",
            "projects": "PROJECTS",
            "certifications": "CERTIFICATIONS",
            "publications": "PUBLICATIONS"
        }
        return headers.get(section_type, section_type.upper().replace("_", " "))
    
    def _get_separator(self, separator_type: str) -> str:
        """Get section separator based on style"""
        separators = {
            "line": "─" * 50,
            "thin_line": "─" * 40,
            "bold_header": "",
            "colored_bar": "━" * 50,
            "none": ""
        }
        return separators.get(separator_type, "")
    
    def _format_personal_info(self, section: ResumeSection, style: Dict) -> str:
        """Format personal info section"""
        # For now, return content as-is with potential centering
        if style.get("header_style") == "centered":
            lines = section.content.strip().split("\n")
            return "\n".join(line.center(60) for line in lines)
        return section.content
    
    def _format_list_section(
        self,
        section: ResumeSection,
        header: str,
        separator: str,
        style: Dict
    ) -> str:
        """Format list-based sections (experience, education, projects)"""
        bullet = self._get_bullet_style(style.get("bullet_style", "circle"))
        
        # Process content - add bullets to list items
        lines = section.content.strip().split("\n")
        formatted_lines = []
        
        for line in lines:
            stripped = line.strip()
            if stripped.startswith(("•", "-", "*", "●", "○")):
                # Replace existing bullet with template bullet
                formatted_lines.append(f"  {bullet} {stripped[1:].strip()}")
            elif stripped and not any(stripped.startswith(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"):
                formatted_lines.append(f"  {bullet} {stripped}")
            else:
                formatted_lines.append(stripped)
        
        content = "\n".join(formatted_lines)
        return f"{header}\n{separator}\n{content}"
    
    def _format_skills(
        self,
        section: ResumeSection,
        header: str,
        separator: str,
        style: Dict
    ) -> str:
        """Format skills section"""
        # Skills can be comma-separated or bulleted
        content = section.content.strip()
        return f"{header}\n{separator}\n{content}"
    
    def _get_bullet_style(self, bullet_type: str) -> str:
        """Get bullet character based on style"""
        bullets = {
            "circle": "•",
            "dash": "–",
            "square": "▪",
            "arrow": "→",
            "none": ""
        }
        return bullets.get(bullet_type, "•")
    
    def _generate_html_preview(
        self,
        sections: List[ResumeSection],
        style: Dict,
        template_id: str
    ) -> str:
        """Generate HTML preview of the formatted resume"""
        
        # Get template-specific CSS classes
        font_family = style.get("font_family", "Arial")
        is_two_column = style.get("columns", 1) == 2
        sidebar_sections = style.get("sidebar_sections", [])
        
        # Start building HTML
        html_parts = [
            f'<div class="resume-preview template-{template_id}" style="font-family: {font_family}, sans-serif;">',
        ]
        
        if is_two_column:
            # Two-column layout (AltaCV style)
            sidebar_content = []
            main_content = []
            
            for section in sections:
                section_html = self._section_to_html(section, style)
                if section.section_type in sidebar_sections:
                    sidebar_content.append(section_html)
                else:
                    main_content.append(section_html)
            
            html_parts.append('<div class="resume-sidebar">')
            html_parts.extend(sidebar_content)
            html_parts.append('</div>')
            html_parts.append('<div class="resume-main">')
            html_parts.extend(main_content)
            html_parts.append('</div>')
        else:
            # Single column layout
            for section in sections:
                html_parts.append(self._section_to_html(section, style))
        
        html_parts.append('</div>')
        
        return "\n".join(html_parts)
    
    def _section_to_html(self, section: ResumeSection, style: Dict) -> str:
        """Convert a single section to HTML"""
        header = self._get_section_header(section.section_type)
        
        if section.section_type == "personal_info":
            return f'<div class="section personal-info">{self._text_to_html(section.content)}</div>'
        
        separator_class = style.get("section_separator", "line").replace("_", "-")
        
        return f'''
        <div class="section section-{section.section_type}">
            <h2 class="section-header separator-{separator_class}">{header}</h2>
            <div class="section-content">{self._text_to_html(section.content)}</div>
        </div>
        '''
    
    def _text_to_html(self, text: str) -> str:
        """Convert plain text to HTML with proper formatting"""
        lines = text.strip().split("\n")
        html_lines = []
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                html_lines.append("<br>")
            elif stripped.startswith(("•", "-", "*", "●", "○", "→", "–", "▪")):
                html_lines.append(f"<li>{stripped[1:].strip()}</li>")
            else:
                html_lines.append(f"<p>{stripped}</p>")
        
        return "\n".join(html_lines)
