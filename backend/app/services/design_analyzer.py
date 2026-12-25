"""
Design analyzer service — uses OpenAI Vision to extract template specifications from target design images.
"""

import io
import base64
import time
import re
import json
from typing import Dict, Any

import fitz  # PyMuPDF
from PIL import Image

from app.services.openai_client import OpenAIClient
from app.config import get_settings


DESIGN_ANALYSIS_PROMPT = """You are an expert resume layout analyzer. Analyze this resume template design image and extract EVERY detail about its layout, typography, colors, and content placement.

Return a JSON object with this EXACT structure:

{{
  "layout": {{
    "columns": 1,
    "sidebar_position": "none",
    "sidebar_width_pct": 0,
    "margins": {{
      "top": "0.5in",
      "bottom": "0.5in",
      "left": "0.6in",
      "right": "0.6in"
    }}
  }},
  "regions": [
    {{
      "name": "header",
      "position": "header",
      "order": 1,
      "contains": ["name", "contact_info"],
      "style": {{
        "background_color": "#FFFFFF",
        "text_color": "#000000",
        "alignment": "center"
      }}
    }}
  ],
  "slot_mapping": {{
    "header_left": ["contact.name"],
    "header_right": ["contact.phone", "contact.email", "contact.website", "contact.location"],
    "sidebar": ["skills"],
    "main_body": ["summary", "experience", "education", "projects"]
  }},
  "styling": {{
    "fonts": {{
      "name_family": "sans-serif",
      "name_size": "24px",
      "name_weight": "bold",
      "name_color": "#000000",
      "name_transform": "none",
      "heading_family": "sans-serif",
      "heading_size": "14px",
      "heading_weight": "bold",
      "heading_color": "#333333",
      "heading_transform": "uppercase",
      "heading_letter_spacing": "1px",
      "body_family": "sans-serif",
      "body_size": "11px",
      "body_color": "#333333",
      "body_line_height": "1.4",
      "subheading_size": "12px",
      "subheading_weight": "bold",
      "date_size": "11px",
      "date_color": "#666666",
      "date_style": "normal"
    }},
    "colors": {{
      "primary": "#000000",
      "secondary": "#666666",
      "accent": "#0066CC",
      "background": "#FFFFFF",
      "sidebar_bg": "#F5F5F5",
      "divider": "#CCCCCC"
    }},
    "dividers": {{
      "type": "line",
      "color": "#CCCCCC",
      "thickness": "1px"
    }},
    "spacing": {{
      "section_gap": "16px",
      "entry_gap": "10px",
      "bullet_indent": "20px",
      "bullet_style": "disc"
    }}
  }}
}}

IMPORTANT RULES:
1. "columns" must be 1 or 2. If the design has a sidebar, set columns to 2.
2. "sidebar_position" must be "left", "right", or "none".
3. "slot_mapping" MUST specify where each resume section goes. This is the MOST important part.
4. Analyze colors precisely — use hex codes.
5. Estimate font sizes carefully based on visual proportions.
6. Return ONLY valid JSON. No markdown, no explanations.
"""


class DesignAnalyzer:
    """Analyzes target design images to extract template specifications using OpenAI Vision."""

    def __init__(self):
        self.settings = get_settings()
        self.model_name = self.settings.openai_model
        self._openai_client = None

        if self.settings.openai_api_key:
            from openai import AsyncOpenAI
            self._openai_client = AsyncOpenAI(api_key=self.settings.openai_api_key)

    async def analyze(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """
        Analyze a target design file and extract template specification.

        Args:
            file_content: Raw bytes of the design file (PDF, JPG, PNG)
            filename: Original filename for format detection

        Returns:
            Template specification dict
        """
        ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

        # Convert to image bytes
        if ext == "pdf":
            image_data = self._pdf_to_image(file_content)
            mime_type = "image/png"
        elif ext in ("jpg", "jpeg"):
            image_data = file_content
            mime_type = "image/jpeg"
        elif ext == "png":
            image_data = file_content
            mime_type = "image/png"
        else:
            raise ValueError(
                f"Unsupported design file format: {ext}. Use PDF, JPG, or PNG."
            )

        print(f"[DesignAnalyzer] Analyzing {filename} ({len(image_data)} bytes)...")

        if not self._openai_client:
            raise ValueError("OpenAI API key not configured. Cannot analyze design.")

        # Convert image to base64 for OpenAI Vision API
        base64_image = base64.b64encode(image_data).decode('utf-8')

        # Determine MIME type
        if mime_type == "image/png":
            image_url = f"data:image/png;base64,{base64_image}"
        else:
            image_url = f"data:image/jpeg;base64,{base64_image}"

        # Call OpenAI Vision API
        import asyncio
        try:
            response = asyncio.run(self._openai_client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": DESIGN_ANALYSIS_PROMPT},
                            {"type": "image_url", "image_url": {"url": image_url}},
                        ],
                    }
                ],
                temperature=0.2,
                reasoning_effort="none",
                max_completion_tokens=4096,
                response_format={"type": "json_object"},
            ))
        except Exception as e:
            print(f"[DesignAnalyzer] OpenAI Vision API error: {e}")
            raise

        # Parse JSON from response
        response_text = response.choices[0].message.content.strip()

        try:
            result = json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from the response
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start >= 0 and end > start:
                result = json.loads(response_text[start:end])
            else:
                raise ValueError(
                    "Could not parse design analysis from OpenAI response."
                )

        # Ensure required keys
        if "layout" not in result:
            result["layout"] = {"columns": 1, "sidebar_position": "none"}
        if "slot_mapping" not in result:
            result["slot_mapping"] = {
                "header_left": ["contact.name"],
                "header_right": ["contact.phone", "contact.email"],
                "main_body": ["summary", "experience", "education", "skills"],
            }
        if "styling" not in result:
            result["styling"] = {}

        print(f"[DesignAnalyzer] Layout: {result['layout'].get('columns', 1)} columns")
        print(f"[DesignAnalyzer] Slot mapping: {list(result['slot_mapping'].keys())}")

        return result

    def _pdf_to_image(self, pdf_content: bytes) -> bytes:
        """Convert first page of PDF to PNG image bytes."""
        doc = fitz.open(stream=pdf_content, filetype="pdf")
        page = doc[0]

        # Render at 2x for better quality
        mat = fitz.Matrix(2.0, 2.0)
        pix = page.get_pixmap(matrix=mat)

        img_bytes = pix.tobytes("png")
        doc.close()
        return img_bytes
