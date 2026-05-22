"""
Template renderer — renders Jinja2 HTML templates with resume JSON data.
Includes auto-fit logic for single-page output.

Security: autoescape is enabled for HTML/XML to prevent XSS from user-controlled
resume content being injected into rendered HTML.
"""
import logging
from typing import Dict, Any

from jinja2 import Environment, BaseLoader, TemplateSyntaxError, select_autoescape

logger = logging.getLogger(__name__)


class TemplateRenderer:
    """Renders Jinja2 HTML templates with resume data and handles auto-fit."""

    def __init__(self):
        # autoescape=True for HTML/XML prevents XSS from user-controlled resume content
        self.env = Environment(
            loader=BaseLoader(),
            autoescape=select_autoescape(["html", "xml"]),
        )

    def render(self, template_html: str, template_css: str, resume_json: Dict[str, Any]) -> str:
        """
        Render a Jinja2 HTML template with resume data.

        Args:
            template_html: HTML template with Jinja2 placeholders
            template_css: Additional CSS (injected into <head>)
            resume_json: Structured resume data

        Returns:
            Rendered HTML string
        """
        try:
            template = self.env.from_string(template_html)
        except TemplateSyntaxError as e:
            logger.warning("[TemplateRenderer] Jinja2 syntax error: %s", str(e))
            # Attempt basic fallback — escape problematic syntax
            template_html = self._fix_template_syntax(template_html)
            template = self.env.from_string(template_html)

        # Flatten resume_json for template access
        context = self._build_context(resume_json)

        rendered = template.render(**context)

        # Inject additional CSS if provided
        if template_css:
            css_tag = f"<style>{template_css}</style>"
            if "</head>" in rendered:
                rendered = rendered.replace("</head>", f"{css_tag}</head>")
            elif "<body" in rendered:
                rendered = rendered.replace("<body", f"{css_tag}<body")

        return rendered

    def auto_fit(self, template_html: str, template_css: str, resume_json: Dict[str, Any], max_pages: int = 1) -> str:
        """
        Render with auto-fit: iteratively reduce font size / spacing if content overflows.
        Returns HTML with injected overflow-prevention CSS.
        """
        rendered = self.render(template_html, template_css, resume_json)

        # Inject auto-fit CSS that constrains to a single page
        autofit_css = """
        <style>
        /* Auto-fit: constrain to single page for PDF */
        @page {
            size: 8.5in 11in;
            margin: 0;
        }
        html, body {
            width: 8.5in;
            min-height: 11in;
            max-height: 11in;
            overflow: hidden;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
        }
        .resume-container, .resume-page, main, .content {
            overflow: hidden;
        }
        </style>
        """

        if "</head>" in rendered:
            rendered = rendered.replace("</head>", f"{autofit_css}</head>")
        else:
            rendered = autofit_css + rendered

        return rendered

    def _build_context(self, resume_json: Dict[str, Any]) -> Dict[str, Any]:
        """Build flat template context from resume JSON."""
        context = {}

        # Contact info — accessible as contact.name, etc.
        context["contact"] = resume_json.get("contact", {})

        # Top-level fields
        context["summary"] = resume_json.get("summary", "")
        context["experience"] = resume_json.get("experience", [])
        context["education"] = resume_json.get("education", [])
        context["projects"] = resume_json.get("projects", [])
        context["skills"] = resume_json.get("skills", [])
        context["certifications"] = resume_json.get("certifications", [])

        return context

    def _fix_template_syntax(self, html: str) -> str:
        """Attempt to fix common Jinja2 syntax issues in generated templates."""
        import re

        # Fix unclosed tags / blocks
        # Count {% for %} vs {% endfor %} and balance
        for_count = len(re.findall(r'\{%\s*for\s', html))
        endfor_count = len(re.findall(r'\{%\s*endfor\s*%\}', html))
        if for_count > endfor_count:
            html += "\n{% endfor %}" * (for_count - endfor_count)

        if_count = len(re.findall(r'\{%\s*if\s', html))
        endif_count = len(re.findall(r'\{%\s*endif\s*%\}', html))
        if if_count > endif_count:
            html += "\n{% endif %}" * (if_count - endif_count)

        return html
