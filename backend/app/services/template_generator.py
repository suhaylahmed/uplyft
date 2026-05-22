"""
Template generator service — uses Kimi to generate HTML+CSS resume templates from template specs.
"""

import json
from typing import Dict, Any, Tuple

from app.services.openai_client import OpenAIClient


TEMPLATE_GENERATION_PROMPT = """You are an expert HTML/CSS resume template developer. Generate a COMPLETE, production-ready HTML resume template that precisely replicates the given design specification.

DESIGN SPECIFICATION:
---
{template_spec}
---

USER'S RESUME DATA STRUCTURE (for reference - use Jinja2 syntax):
---
{resume_schema}
---

GENERATE a single-file HTML template using Jinja2 syntax for data binding.

REQUIREMENTS:
1. The template must be a COMPLETE HTML document with embedded <style> tag.
2. Use Jinja2 template syntax:
   - {{{{ contact.name }}}}, {{{{ contact.email }}}}, {{{{ contact.phone }}}}, etc.
   - {{% for exp in experience %}} ... {{% endfor %}}
   - {{% for edu in education %}} ... {{% endfor %}}
   - {{% for proj in projects %}} ... {{% endfor %}}
   - {{% for skill in skills %}} ... {{% endfor %}}
   - {{% if summary %}} ... {{% endif %}}
   - For bullet points: {{% for bullet in exp.bullets %}} ... {{% endfor %}}
   - For skill items: {{% for item in skill.items %}} ... {{% endfor %}}
3. Follow the slot_mapping EXACTLY from the design spec to place content in correct regions.
4. Match the styling (fonts, colors, spacing, dividers) from the spec precisely.
5. The page MUST be sized for US Letter (8.5in × 11in) for PDF export.
6. Include @page CSS rule for print margins.
7. Use Google Fonts via @import if a specific font family is detected.
8. Make the template responsive for screen preview but optimized for print.

RETURN a JSON object with TWO keys:
{{
  "html": "<complete HTML template with embedded styles and Jinja2 placeholders>",
  "css": "<any additional CSS that should be injected separately, or empty string>"
}}

Return ONLY valid JSON. No markdown fences, no explanations.
"""

RESUME_SCHEMA_REF = """{
  "contact": {"name": "", "email": "", "phone": "", "website": "", "location": "", "linkedin": ""},
  "summary": "string",
  "experience": [{"company": "", "role": "", "dates": "", "location": "", "bullets": ["..."]}],
  "education": [{"institution": "", "degree": "", "dates": "", "gpa": "", "details": ["..."]}],
  "projects": [{"name": "", "description": "", "technologies": "", "bullets": ["..."]}],
  "skills": [{"category": "", "items": ["..."]}]
}"""


class TemplateGenerator:
    """Generates HTML+CSS resume templates from design specifications using OpenAI."""

    def __init__(self):
        self.llm = OpenAIClient()

    async def generate(self, template_spec: Dict[str, Any]) -> Tuple[str, str]:
        """
        Generate HTML template + CSS from a design specification.

        Args:
            template_spec: Template specification from DesignAnalyzer

        Returns:
            Tuple of (template_html, template_css)
        """
        spec_str = json.dumps(template_spec, indent=2)
        prompt = TEMPLATE_GENERATION_PROMPT.format(
            template_spec=spec_str, resume_schema=RESUME_SCHEMA_REF
        )

        print("[TemplateGenerator] Generating HTML+CSS template via Groq...")
        result = await self.llm.generate(prompt)

        template_html = result.get("html", "")
        template_css = result.get("css", "")

        if not template_html:
            raise ValueError("Groq did not return an HTML template.")

        # Verify essential Jinja2 placeholders exist
        required_placeholders = ["contact.name", "experience", "education"]
        for placeholder in required_placeholders:
            if placeholder not in template_html:
                print(
                    f"[TemplateGenerator] WARNING: Missing placeholder '{placeholder}' in template"
                )

        print(
            f"[TemplateGenerator] Generated template: {len(template_html)} chars HTML, {len(template_css)} chars CSS"
        )
        return template_html, template_css
