"""
Vision-based resume parser using GPT-4o.
Renders PDF pages as images and sends them to GPT-4o vision with a layout-aware
system prompt, preserving multi-column, sidebar, and image-based resume structures.
"""

import base64
import io
import json
import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert resume parser and analyzer. You will receive resumes that may be:
- Multi-column or sidebar layouts (skills/contact on left, content on right)
- PDFs rendered as images (scanned or designed resumes)
- Resumes with tables (e.g., education in tabular format)
- Resumes mixing sections non-linearly

## PARSING RULES

1. **Multi-column layouts**: Always read LEFT column fully first, then RIGHT column.
   Do NOT read left-to-right line by line across columns.

2. **Sidebar sections**: Treat sidebar items (Skills, Languages, Certifications,
   Softwares) as structured lists, not prose. Extract each item individually.

3. **Tables**: Parse education/experience tables row by row.
   Extract: Qualification | Institution | Stream | Grade | Year as separate fields.

4. **Visual resumes**: If the resume appears image-based, extract ALL visible
   text including section headers, bullet points, dates, and labels — even if
   they appear in decorative elements.

5. **Date ranges**: Always extract start AND end dates. "Current"/"Present" = ongoing.

## OUTPUT FORMAT

Always return a structured JSON with these exact fields:

{
  "contact": { "name": "", "email": "", "phone": "", "website": "", "location": "", "linkedin": "" },
  "summary": "",
  "experience": [{ "company": "", "role": "", "dates": "", "location": "", "bullets": [] }],
  "education": [{ "institution": "", "degree": "", "dates": "", "gpa": "", "details": [] }],
  "projects": [{ "name": "", "description": "", "technologies": "", "bullets": [] }],
  "skills": [{ "category": "", "items": [] }],
  "certifications": [{ "name": "", "issuer": "", "date": "", "credential_id": "" }]
}

## ACCURACY RULES

- NEVER skip sidebar content — it often contains key skills and certifications
- If a section is visually separated (box, color, border), still extract it
- Enrollment numbers, IDs, or reference numbers should be captured under contact
- Do not hallucinate missing fields — use null for truly absent data
- If two columns seem to overlap, prioritize the one with more context
- Return ONLY valid JSON. No markdown fences, no explanation, no commentary."""


class VisionResumeParser:
    """Parse PDF resumes using GPT-4o vision to preserve visual layout."""

    def __init__(self):
        from app.config import get_settings
        self._settings = get_settings()

    async def parse_pdf(self, file_bytes: bytes) -> Optional[Dict[str, Any]]:
        """
        Render PDF pages as images and parse via GPT-4o vision.
        Returns a validated resume dict or None if parsing fails.
        """
        try:
            page_images = self._render_pdf_pages(file_bytes)
        except Exception as e:
            logger.warning("PDF rendering failed: %s", e)
            return None

        if not page_images:
            return None

        try:
            raw = await self._call_gpt4o_vision(page_images)
            return self._parse_json(raw)
        except Exception as e:
            logger.warning("GPT-4o vision call failed: %s", e)
            return None

    def _render_pdf_pages(self, file_bytes: bytes) -> List[str]:
        """Render up to 3 PDF pages as base64-encoded PNG strings."""
        import pdfplumber

        page_images: List[str] = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages[:3]:
                img = page.to_image(resolution=150)
                buf = io.BytesIO()
                img.original.save(buf, format="PNG")
                page_images.append(base64.b64encode(buf.getvalue()).decode("utf-8"))
        return page_images

    async def _call_gpt4o_vision(self, page_images: List[str]) -> str:
        """Send page images to GPT-4o vision and return raw text response."""
        from openai import AsyncOpenAI

        if not self._settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        content: List[Dict[str, Any]] = []
        for i, b64 in enumerate(page_images):
            content.append({"type": "text", "text": f"Page {i + 1}:"})
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/png;base64,{b64}",
                    "detail": "high",
                },
            })
        content.append({
            "type": "text",
            "text": "Parse the full resume above. Return ONLY valid JSON matching the schema in your instructions.",
        })

        client = AsyncOpenAI(api_key=self._settings.openai_api_key)
        response = await client.chat.completions.create(
            model=self._settings.openai_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": content},
            ],
            reasoning_effort="none",
            max_completion_tokens=4096,
            temperature=0.0,
        )
        return response.choices[0].message.content or ""

    def _parse_json(self, raw: str) -> Optional[Dict[str, Any]]:
        """Extract and validate JSON from the model response."""
        text = raw.strip()

        # Strip markdown code fences
        if text.startswith("```"):
            lines = text.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{[\s\S]*\}", text)
            if match:
                try:
                    data = json.loads(match.group(0))
                except json.JSONDecodeError:
                    return None
            else:
                return None

        required = {"contact", "summary", "experience", "education", "skills"}
        if not isinstance(data, dict) or not required.issubset(data.keys()):
            return None
        if not isinstance(data.get("contact"), dict):
            return None
        if not isinstance(data.get("experience"), list):
            return None
        if not isinstance(data.get("education"), list):
            return None
        if not isinstance(data.get("skills"), list):
            return None

        data.setdefault("projects", [])
        data.setdefault("certifications", [])
        return data
