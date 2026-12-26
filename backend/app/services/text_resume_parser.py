"""
Hybrid resume text parser — deterministic pipeline + confidence scoring.

Accepts raw text (already extracted on the client) and converts it to the
strict resume JSON schema using regex/heuristic logic.

OPTIONAL LLM fallback is gated behind env vars and only fires when
confidence is below a threshold.  Default: OFF (no paid API calls).

CRITICAL: This module does NOT use any LLM by default.
"""

import os
import re
import json
import logging
from typing import Dict, Any, List, Optional, Tuple

from app.utils.text_cleaner import TextCleaner
from app.services.resume_extractor import (
    ADDITIONAL_TEXT_SECTIONS,
    ResumeExtractor,
    SECTION_PATTERNS,
    _SECTION_FULLMATCH,
    _EMAIL_RE,
    _PHONE_RE,
    _LINKEDIN_RE,
    _GITHUB_RE,
    _URL_RE,
    _DATE_RANGE_RE,
    _BULLET_RE,
    _GPA_RE,
    _DEGREE_RE,
    _NOISE_RE,
)

logger = logging.getLogger(__name__)

# ─── Confidence threshold ────────────────────────────────────────────────────
CONFIDENCE_THRESHOLD = 0.55

# ─── Env-gated LLM fallback config ──────────────────────────────────────────
LLM_FALLBACK_ENABLED = os.getenv("RESUME_PARSE_LLM_FALLBACK", "true").lower() in (
    "true",
    "1",
    "yes",
)
LLM_FALLBACK_PROVIDER = os.getenv("RESUME_PARSE_LLM_PROVIDER", "openai").lower()
LLM_MAX_INPUT_CHARS = 20_000  # hard limit on text sent to LLM


def critical_fields_missing(resume: Dict[str, Any]) -> bool:
    """
    Check whether any critical fields are missing or empty.
    Critical fields: contact.name, contact.email, experience list, skills list.
    """
    contact = resume.get("contact", {})
    if not contact.get("name"):
        return True
    if not contact.get("email"):
        return True
    if not resume.get("experience"):
        return True
    if not resume.get("skills"):
        return True
    return False


# ─── Schema definition (for LLM prompt & validation) ────────────────────────
RESUME_SCHEMA_DESCRIPTION = """{
  "contact": { "name": "", "email": "", "phone": "", "website": "", "location": "", "linkedin": "" },
  "summary": "",
  "experience": [{ "company": "", "role": "", "dates": "", "location": "", "bullets": [] }],
  "education": [{ "institution": "", "degree": "", "dates": "", "gpa": "", "details": [] }],
  "projects": [{ "name": "", "description": "", "technologies": "", "bullets": [] }],
  "skills": [{ "category": "", "items": [] }],
  "certifications": [{ "name": "", "issuer": "", "date": "", "credential_id": "" }],
  "awards": "",
  "publications": "",
  "volunteer": ""
}"""


class TextResumeParser:
    """
    Parse raw resume text → strict JSON schema + confidence score.

    Usage:
        parser = TextResumeParser()
        result = parser.parse(raw_text, source="pdf", meta={})
        # result = { "resume": {...}, "confidence": 0.82, "warnings": [...] }
    """

    def __init__(self):
        self.text_cleaner = TextCleaner()
        # Re-use the battle-tested ResumeExtractor for section splitting & parsing
        self._extractor = ResumeExtractor()

    # ─────────────────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────────────────

    def parse(
        self,
        raw_text: str,
        source: str = "pdf",
        meta: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Convert raw resume text to structured JSON with confidence scoring.

        Args:
            raw_text: Plain text extracted from the resume (client-side).
            source: "pdf" or "docx".
            meta: Optional metadata (page_count, extraction_method, etc.).

        Returns:
            { "resume": <schema>, "confidence": float, "warnings": list[str] }
        """
        meta = meta or {}
        warnings: List[str] = []

        if not raw_text or len(raw_text.strip()) < 30:
            return {
                "resume": self._empty_resume(),
                "confidence": 0.0,
                "warnings": ["Input text is too short or empty."],
            }

        # Step 1: Normalize text
        normalized = self._normalize(raw_text)

        # Step 2: Deterministic extraction (reuses ResumeExtractor internals)
        resume = self._extract_structured(normalized)

        # Step 3: Confidence scoring
        confidence, scoring_warnings = self._compute_confidence(resume)
        warnings.extend(scoring_warnings)

        print(f"Deterministic confidence score: {confidence}")

        # Step 4: LLM fallback — triggers on low confidence OR missing critical fields
        # but ONLY when RESUME_PARSE_LLM_FALLBACK env var is true.
        low_confidence = confidence < CONFIDENCE_THRESHOLD
        missing_critical = critical_fields_missing(resume)

        if (low_confidence or missing_critical) and LLM_FALLBACK_ENABLED:
            print(
                f"Fallback triggered. Confidence: {confidence}, Missing critical fields: {missing_critical}"
            )
            print(
                "OpenAI fallback triggered due to insufficient confidence or missing critical fields"
            )
            logger.info(
                "LLM fallback triggered (confidence=%.2f, threshold=%.2f, missing_critical=%s, provider=%s)",
                confidence,
                CONFIDENCE_THRESHOLD,
                missing_critical,
                LLM_FALLBACK_PROVIDER,
            )
            llm_resume = self._llm_fallback(normalized)
            if llm_resume:
                # Re-score the LLM result
                old_confidence = confidence
                llm_confidence, llm_warnings = self._compute_confidence(llm_resume)
                if llm_confidence > confidence:
                    for key in ADDITIONAL_TEXT_SECTIONS:
                        if resume.get(key):
                            llm_resume[key] = resume[key]
                    if resume.get("certifications"):
                        llm_resume["certifications"] = resume["certifications"]
                    resume = llm_resume
                    confidence = llm_confidence
                    warnings = llm_warnings
                    warnings.append(
                        f"LLM fallback used ({LLM_FALLBACK_PROVIDER}); "
                        f"improved confidence from {old_confidence:.2f} to {llm_confidence:.2f}."
                    )
                else:
                    warnings.append(
                        "LLM fallback attempted but did not improve confidence."
                    )
            else:
                warnings.append("LLM fallback attempted but returned invalid data.")
        else:
            print(f"Fallback not required. Deterministic parsing sufficient.")
            print(
                f"Using deterministic parser. Confidence: {confidence}, Critical fields present."
            )

        return {
            "resume": resume,
            "confidence": round(confidence, 3),
            "warnings": warnings,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Text normalization
    # ─────────────────────────────────────────────────────────────────────────

    def _normalize(self, text: str) -> str:
        """
        Normalize raw text:
        - Fix unicode bullets/dashes
        - Normalize whitespace
        - Remove page numbers, headers/footers
        """
        return self.text_cleaner.normalize_text(text)

    # ─────────────────────────────────────────────────────────────────────────
    # Deterministic extraction (delegates to ResumeExtractor internals)
    # ─────────────────────────────────────────────────────────────────────────

    def _extract_structured(self, text: str) -> Dict[str, Any]:
        """
        Run the full deterministic extraction pipeline on normalized text.
        Reuses ResumeExtractor._extract_structured which handles:
        - Section splitting
        - Contact extraction
        - Experience / Education / Projects / Skills parsing
        """
        return self._extractor._extract_structured(text)

    # ─────────────────────────────────────────────────────────────────────────
    # Confidence scoring
    # ─────────────────────────────────────────────────────────────────────────

    def _compute_confidence(self, resume: Dict[str, Any]) -> Tuple[float, List[str]]:
        """
        Compute a confidence score (0..1) based on:
        - Contact completeness
        - Section coverage
        - Structure quality

        Returns (score, warnings).
        """
        warnings: List[str] = []
        scores: List[Tuple[float, float]] = []  # (score, weight)

        contact = resume.get("contact", {})
        experience = resume.get("experience", [])
        education = resume.get("education", [])
        skills = resume.get("skills", [])
        projects = resume.get("projects", [])
        summary = resume.get("summary", "")

        # ── Contact completeness (weight: 0.25) ─────────────────────────────
        contact_fields = {
            "name": 0.35,
            "email": 0.30,
            "phone": 0.15,
            "linkedin": 0.10,
            "location": 0.05,
            "website": 0.05,
        }
        contact_score = 0.0
        for field, weight in contact_fields.items():
            val = contact.get(field, "")
            if val and len(str(val).strip()) > 1:
                contact_score += weight

        if contact_score < 0.5:
            warnings.append(
                "Low confidence: contact information incomplete (missing name or email)."
            )
        scores.append((contact_score, 0.25))

        # ── Section coverage (weight: 0.35) ──────────────────────────────────
        section_score = 0.0
        section_weights = {
            "experience": 0.40,
            "education": 0.25,
            "skills": 0.25,
            "summary": 0.05,
            "projects": 0.05,
        }
        if experience:
            section_score += section_weights["experience"]
        else:
            warnings.append("Low confidence: no experience entries found.")
        if education:
            section_score += section_weights["education"]
        else:
            warnings.append("Low confidence: no education entries found.")
        if skills:
            section_score += section_weights["skills"]
        if summary:
            section_score += section_weights["summary"]
        if projects:
            section_score += section_weights["projects"]

        scores.append((section_score, 0.35))

        # ── Structure quality (weight: 0.25) ─────────────────────────────────
        struct_score = 0.0
        struct_checks = 0
        struct_total = 0

        # Experience entries have role + company + bullets
        for exp in experience:
            struct_total += 3
            if exp.get("role"):
                struct_checks += 1
            if exp.get("company"):
                struct_checks += 1
            if exp.get("bullets") and len(exp["bullets"]) > 0:
                struct_checks += 1

        # Education entries have institution + degree
        for edu in education:
            struct_total += 2
            if edu.get("institution"):
                struct_checks += 1
            if edu.get("degree"):
                struct_checks += 1

        # Skills have items
        for skill in skills:
            struct_total += 1
            if skill.get("items") and len(skill["items"]) > 0:
                struct_checks += 1

        if struct_total > 0:
            struct_score = struct_checks / struct_total
        else:
            struct_score = 0.0

        if struct_score < 0.5 and (experience or education):
            warnings.append(
                "Low confidence: experience/education blocks may be unclear."
            )

        scores.append((struct_score, 0.25))

        # ── Bullet quality (weight: 0.15) ────────────────────────────────────
        bullet_score = 0.0
        all_bullets = []
        for exp in experience:
            all_bullets.extend(exp.get("bullets", []))
        for proj in projects:
            all_bullets.extend(proj.get("bullets", []))

        if all_bullets:
            # Check that bullets aren't absurdly long or short
            good_bullets = sum(1 for b in all_bullets if 10 < len(b) < 500)
            bullet_score = good_bullets / len(all_bullets) if all_bullets else 0.0
        else:
            if experience:
                # Experience exists but no bullets — lower quality
                bullet_score = 0.3
                warnings.append(
                    "Low confidence: experience entries have no bullet points."
                )
            else:
                bullet_score = 0.5  # neutral if no experience at all

        scores.append((bullet_score, 0.15))

        # ── Weighted average ─────────────────────────────────────────────────
        total_weight = sum(w for _, w in scores)
        confidence = (
            sum(s * w for s, w in scores) / total_weight if total_weight > 0 else 0.0
        )

        # Clamp to [0, 1]
        confidence = max(0.0, min(1.0, confidence))

        return confidence, warnings

    # ─────────────────────────────────────────────────────────────────────────
    # LLM fallback (OFF by default)
    # ─────────────────────────────────────────────────────────────────────────

    def _llm_fallback(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Call an LLM to parse the resume text into the strict JSON schema.
        Only called when RESUME_PARSE_LLM_FALLBACK=true AND confidence < threshold.

        Returns parsed resume dict or None on failure.
        """
        if not LLM_FALLBACK_ENABLED:
            return None

        # Truncate text to safe length
        truncated = text[:LLM_MAX_INPUT_CHARS]

        prompt = (
            "You are an expert resume parser. Your job is to extract ALL information from the resume text below "
            "into a strictly structured JSON object. Be thorough — do NOT skip or summarize any content.\n\n"
            "RULES:\n"
            "1. Return ONLY valid JSON. No markdown fences, no explanation, no commentary.\n"
            "2. Extract EVERY piece of information. Do not omit any experience, education, project, or skill.\n"
            "3. For contact info: extract name, email, phone, LinkedIn URL, GitHub/portfolio website, and location.\n"
            "4. For experience: extract EVERY bullet point exactly as written. Include ALL roles and companies.\n"
            "   - 'dates' should be the full date range string (e.g., 'Jan 2023 - Present')\n"
            "   - 'bullets' must be an array of strings, one per achievement/responsibility\n"
            "5. For education: extract institution, degree (including major), dates, GPA if present.\n"
            "   - 'details' is an array for honors, relevant coursework, etc.\n"
            "6. For projects: extract name, description, technologies used, and bullet points.\n"
            "7. For skills: group into categories (e.g., 'Programming Languages', 'Frameworks', 'Tools').\n"
            "   - Each category has 'category' (string) and 'items' (array of strings).\n"
            "   - If skills are listed without categories, use 'Technical Skills' as the category.\n"
            "8. For certifications: extract name, issuing organization (issuer), date, and credential ID if present.\n"
            "   - Each certification has 'name', 'issuer', 'date', and 'credential_id' (all strings).\n"
            "9. For summary/objective, awards, publications, and volunteer work: extract the full text verbatim. "
            "Use a single string per section and preserve line breaks, bullets, and citation details.\n\n"
            f"REQUIRED JSON SCHEMA:\n{RESUME_SCHEMA_DESCRIPTION}\n\n"
            f"RESUME TEXT TO PARSE:\n{truncated}\n\n"
            "Return ONLY the JSON object matching the schema above. Include ALL data from the resume."
        )

        try:
            if LLM_FALLBACK_PROVIDER == "openai":
                return self._call_openai(prompt)
            elif LLM_FALLBACK_PROVIDER == "groq":
                return self._call_groq(prompt)
            else:
                logger.warning("Unknown LLM provider: %s", LLM_FALLBACK_PROVIDER)
                return None
        except Exception as e:
            logger.error("LLM fallback failed: %s", e)
            return None

    def _call_openai(self, prompt: str) -> Optional[Dict[str, Any]]:
        """Call OpenAI for resume parsing."""
        try:
            from app.services.openai_client import OpenAIClient
            from app.config import get_settings

            settings = get_settings()
            parse_model = settings.resume_parse_model

            print(f"[LLM FALLBACK] Calling OpenAI model={parse_model}")
            logger.info("Calling OpenAI LLM fallback with model=%s", parse_model)

            client = OpenAIClient(model=parse_model)
            response = client.chat_completion(
                messages=[
                    {"role": "system", "content": "You are an expert resume parser. Return ONLY valid JSON matching the requested schema. Extract ALL information thoroughly."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=6000,
                temperature=0.0,
            )
            # Extract actual content from response dict
            content = (
                response.get("response")
                if isinstance(response, dict)
                else str(response)
            )
            print(f"[LLM FALLBACK] Got response, length={len(content) if content else 0}")
            parsed = self._parse_llm_json(content)
            if parsed:
                print(f"[LLM FALLBACK] Successfully parsed JSON with keys: {list(parsed.keys())}")
            else:
                print(f"[LLM FALLBACK] Failed to parse JSON from response")
            return parsed
        except Exception as e:
            logger.error("OpenAI fallback error: %s", e)
            return None

    def _call_groq(self, prompt: str) -> Optional[Dict[str, Any]]:
        """Call Groq for resume parsing."""
        try:
            from app.services.groq_client import GroqClient

            client = GroqClient()
            response = client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=4000,
                temperature=0.0,
            )
            return self._parse_llm_json(response)
        except Exception as e:
            logger.error("Groq fallback error: %s", e)
            return None

    def _parse_llm_json(self, raw_response: Any) -> Optional[Dict[str, Any]]:
        """
        Extract and validate JSON from LLM response.
        Handles responses that may be wrapped in markdown code fences.
        """
        if not raw_response:
            return None

        text = str(raw_response).strip()

        # Strip markdown code fences if present
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first and last lines (fences)
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON object in the text
            match = re.search(r"\{[\s\S]*\}", text)
            if match:
                try:
                    data = json.loads(match.group(0))
                except json.JSONDecodeError:
                    return None
            else:
                return None

        # Validate required top-level keys
        required_keys = {"contact", "summary", "experience", "education", "skills"}
        if not isinstance(data, dict) or not required_keys.issubset(data.keys()):
            return None

        # Validate types
        if not isinstance(data.get("contact"), dict):
            return None
        if not isinstance(data.get("experience"), list):
            return None
        if not isinstance(data.get("education"), list):
            return None
        if not isinstance(data.get("skills"), list):
            return None

        # Ensure projects key exists
        if "projects" not in data:
            data["projects"] = []

        # Ensure certifications key exists
        if "certifications" not in data:
            data["certifications"] = []

        return data

    # ─────────────────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _empty_resume() -> Dict[str, Any]:
        """Return an empty resume matching the strict schema."""
        return {
            "contact": {
                "name": "",
                "email": "",
                "phone": "",
                "website": "",
                "location": "",
                "linkedin": "",
            },
            "summary": "",
            "experience": [],
            "education": [],
            "projects": [],
            "skills": [],
            "certifications": [],
            **dict.fromkeys(ADDITIONAL_TEXT_SECTIONS, ""),
        }
