"""
Resume content extractor — parses source resume using DETERMINISTIC logic only.
NO LLM/OpenAI/Gemini/Groq calls. All extraction is done locally via regex and heuristics.

Key improvements:
- Broader, case-insensitive section header detection (covers ALL-CAPS and Title Case headers)
- Smarter experience parsing: handles role/company on separate lines, dates on own lines
- Better education parsing: correctly assigns institution vs degree
- Improved contact extraction: location from many formats, handles inline separators
- More robust skills parsing: handles dash/comma/pipe separated lists without category
- Project parsing: fixes false-positive new-project detection on long non-bullet lines
- Comprehensive date range patterns including months-only ranges
"""

import re
from typing import Dict, Any, List, Tuple, Optional

from app.services.resume_parser import ResumeParser


# ─── Section header keywords per canonical key ─────────────────────────────
# Patterns are matched against STRIPPED, COLON-STRIPPED line text (fullmatch, IGNORECASE)
SECTION_PATTERNS: List[Tuple[str, List[str]]] = [
    ("summary", [
        r"(?:professional\s+|executive\s+|career\s+)?summary",
        r"(?:career\s+)?objective",
        r"(?:professional\s+)?profile",
        r"about\s+me",
        r"overview",
        r"personal\s+statement",
        r"statement\s+of\s+purpose",
        r"professional\s+overview",
        r"career\s+summary",
        r"(?:career\s+|professional\s+)?highlights?",
    ]),
    ("experience", [
        r"(?:professional\s+|work\s+|relevant\s+|related\s+|industry\s+)?experience",
        r"employment(?:\s+history)?",
        r"work\s+history",
        r"career\s+history",
        r"professional\s+background",
        r"internship(?:s)?",
        r"positions?\s+held",
        r"professional\s+experience",
        r"job\s+history",
        r"(?:relevant\s+)?experience\s+(?:and|&)\s+leadership",
        r"additional\s+(?:professional\s+|work\s+|relevant\s+)?experience",
    ]),
    ("education", [
        r"education(?:al\s+(?:background|qualifications?))?",
        r"academic(?:\s+(?:background|history))?",
        r"academics",
        r"degrees?\s+(?:and\s+)?(?:certifications?)?",
        r"qualifications?",
        r"educational\s+qualifications",
        r"education\s+(?:and|&)\s+(?:certifications?|training)",
        r"additional\s+education",
    ]),
    ("projects", [
        r"(?:personal\s+|academic\s+|selected\s+|key\s+|notable\s+)?projects?",
        r"portfolio",
        r"side\s+projects?",
        r"open[\s-]?source",
        r"project\s+experience",
        r"additional\s+projects?",
    ]),
    ("skills", [
        r"(?:technical\s+|core\s+|key\s+|professional\s+|hard\s+|soft\s+)?skills?",
        r"technologies",
        r"tech(?:nical)?\s+stack",
        r"competenc(?:y|ies)",
        r"proficienc(?:y|ies)",
        r"tools?\s*(?:&|and)\s*technologies",
        r"expertise",
        r"areas?\s+of\s+expertise",
        r"technical\s+(?:knowledge|proficiency)",
        r"languages?\s*(?:&|and)?\s*(?:frameworks?|tools?)?",
        r"programming\s+languages",
        r"software\s+skills",
        r"(?:technical\s+)?skills?\s+(?:and|&)\s+(?:competenc(?:y|ies)|technologies|tools)",
        r"additional\s+skills?",
    ]),
    ("certifications", [
        r"certifications?",
        r"licenses?\s*(?:&\s*certifications?)?",
        r"professional\s+development",
        r"credentials?",
        r"accreditations?",
        r"certificates?",
    ]),
    ("awards", [
        r"awards?\s*(?:(?:&|and)\s*honors?)?",
        r"honors?\s*(?:(?:&|and)\s*awards?)?",
        r"achievements?",
        r"recognition",
        r"accolades?",
    ]),
    ("publications", [
        r"(?:selected\s+|academic\s+|research\s+)?publications?",
        r"research(?:\s+(?:work|publications?))?",
        r"papers?",
        r"articles?",
    ]),
    ("volunteer", [
        r"volunteer(?:ing)?(?:\s+(?:work|experience|service))?",
        r"community\s+(?:service|involvement|work)",
        r"civic\s+engagement",
    ]),
]

# Pre-compile one big regex for fast section detection
_SECTION_FULLMATCH = re.compile(
    r"^(?:" +
    "|".join(
        pat
        for _, patterns in SECTION_PATTERNS
        for pat in patterns
    ) +
    r")$",
    re.IGNORECASE,
)

# ─── Contact field regex patterns ─────────────────────────────────────────────
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(
    r"(?<!\d)"               # not preceded by digit
    r"(?:\+?1[\s.\-]?)?"     # optional country code
    r"(?:\(?\d{3}\)?[\s.\-]?)"  # area code
    r"\d{3}[\s.\-]?\d{4}"   # rest of number
    r"(?!\d)"                # not followed by digit
)
_LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-]+", re.IGNORECASE)
_GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+", re.IGNORECASE)
_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?[a-zA-Z0-9][\w\-.]*\.[a-zA-Z]{2,}(?:/[^\s]*)?"
)

# Date range patterns  (Jan 2020 – Present, 2019-2023, 01/2020 – 12/2023, etc.)
_DATE_RANGE_RE = re.compile(
    r"(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?\s*\d{4}"
    r"|\d{1,2}/\d{4}"
    r"|\d{4})"
    r"\s*(?:–|—|−|-|to)\s*"
    r"(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?\s*\d{4}"
    r"|\d{1,2}/\d{4}"
    r"|\d{4}"
    r"|[Pp]resent|[Cc]urrent|[Nn]ow|[Oo]ngoing)",
    re.IGNORECASE,
)

_SINGLE_YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
_EDUCATION_YEAR_RE = re.compile(r"(?:^|[|,]\s*|\b(?:graduated|expected)\s*:?\s*)((?:19|20)\d{2})$", re.IGNORECASE)

# Bullet point markers
_BULLET_RE = re.compile(r"^\s*[•●○◦▪▸▹–—\-\*✓✗►◆◇★]\s+")

# GPA pattern
_GPA_RE = re.compile(r"\bGPA[:\s]*(\d+\.?\d*(?:\s*/\s*\d+\.?\d*)?)", re.IGNORECASE)

# Degree keyword patterns
_DEGREE_RE = re.compile(
    r"\b(?:B\.?S\.?|B\.?A\.?|B\.?E\.?|B\.?Sc\.?|M\.?S\.?|M\.?A\.?|M\.?Eng\.?|M\.?Sc\.?|"
    r"Ph\.?D\.?|MBA|B\.?B\.?A\.?|B\.?Tech\.?|M\.?Tech\.?|"
    r"Associate|Bachelor|Master(?:s)?|Doctor(?:ate)?|"
    r"High\s+School|Diploma|Certificate|A\.?A\.?|A\.?S\.?)",
    re.IGNORECASE,
)

# Separator between role and company or name and title (inline)
_SEP_RE = re.compile(r"\s*(?:\s–\s|\s—\s|\s\|\s|,\s+(?=\b[A-Z]))\s*")

# Noise lines to skip (page numbers, website watermarks, etc.)
_NOISE_RE = re.compile(
    r"^(?:page\s+\d+\s+of\s+\d+|resume|curriculum\s+vitae|cv|\d{1,3})$",
    re.IGNORECASE,
)

# Role title keywords (used in experience parsing)
_ROLE_KEYWORDS_RE = re.compile(
    r"\b(?:engineer|developer|analyst|manager|director|designer|"
    r"lead|senior|junior|associate|intern|consultant|architect|"
    r"scientist|researcher|specialist|coordinator|administrator|"
    r"officer|president|executive|chief|head|principal|staff|"
    r"full[\s-]?stack|front[\s-]?end|back[\s-]?end|devops|"
    r"software|product|data|machine\s*learning|ai|ml|cloud|"
    r"strategist|technician|programmer|coder|developer|"
    r"vp|vice\s+president|ceo|cto|cfo|cmo|coo|founder|"
    r"owner|partner|director|supervisor|lead|head|"
    r"representative|agent|associate|assistant|"
    r"coordinator|planner|specialist|generalist|"
    r"nurse|doctor|physician|therapist|teacher|"
    r"professor|instructor|educator|trainer|coach|"
    r"writer|editor|author|journalist|reporter|"
    r"sales|marketing|business|operations|finance|"
    r"accountant|auditor|banker|investor|trader|"
    r"lawyer|attorney|paralegal|legal|"
    r"hr|recruiter|talent|people|"
    r"designer|artist|creative|photographer|"
    r"mechanic|technician|electrician|plumber|"
    r"driver|operator|worker|laborer)\b",
    re.IGNORECASE,
)

# Company name indicators (used in experience parsing)
_COMPANY_INDICATORS_RE = re.compile(
    r"\b(?:inc\.?|corp\.?|corporation|llc|ltd\.?|limited|"
    r"company|co\.?|group|partners|holdings|enterprises|"
    r"solutions|systems|services|technologies|tech|"
    r"labs|studio|studios|agency|firm|consulting|"
    r"international|global|worldwide|industries|"
    r"foundation|association|organization|institute|"
    r"university|college|school|academy|hospital|"
    r"bank|capital|ventures|investments|trust|"
    r"amazon|google|microsoft|apple|meta|facebook|"
    r"netflix|tesla|uber|airbnb|twitter|linkedin|"
    r"salesforce|oracle|ibm|intel|nvidia|adobe|"
    r"shopify|spotify|slack|zoom|stripe|square)\b",
    re.IGNORECASE,
)

# University/institution indicators (used in education parsing)
_INSTITUTION_INDICATORS_RE = re.compile(
    r"\b(?:university|college|school|institute|academy|"
    r"polytechnic|conservatory|center|centre|"
    r"campus|academy|institution|"
    r"of\s+(?:technology|science|arts|business|engineering|"
    r"medicine|law|management|computing|design)|"
    r"state\s+university|"
    r"university\s+of\s+\w+|"
    r"\w+\s+(?:university|college|institute))\b",
    re.IGNORECASE,
)

# University abbreviations (used in education parsing)
_UNI_ABBREVIATIONS_RE = re.compile(
    r"\b(?:MIT|UC\s+\w+|NYU|USC|UCLA|Stanford|Harvard|"
    r"Yale|Princeton|Columbia|Cornell|Dartmouth|"
    r"Brown|UPenn|CMU|GT|Caltech|Berkeley|"
    r"Georgia\s+Tech|Texas\s+A&M|UNC|UVA|"
    r"Duke|Northwestern|Chicago|Michigan|"
    r"Illinois|Purdue|UIUC|UT\s+Austin|UW|"
    r"Washington|Oregon|Colorado|Arizona|"
    r"Florida|Georgia|North\s+Carolina|Virginia|"
    r"Maryland|Rutgers|Ohio\s+State|Penn\s+State|"
    r"Michigan\s+State|Iowa\s+State|Kansas\s+State|"
    r"Oklahoma\s+State|Texas\s+Tech|"
    r"IIT|NIT|BITS|VIT|IIM|ISB|"
    r"Oxford|Cambridge|Imperial|UCL|LSE|"
    r"KCL|Edinburgh|Manchester|Bristol|"
    r"Toronto|UBC|McGill|Waterloo|"
    r"Melbourne|Sydney|ANU|UNSW|"
    r"ETH\s+Zurich|EPFL|TUM|TU\s+\w+|"
    r"Tsinghua|Peking|Fudan|Zhejiang|"
    r"Seoul\s+National|Tokyo|Kyoto|"
    r"NUS|NTU|SMU|"
    r"IIT\s+(?:Bombay|Delhi|Madras|Kharagpur|Kanpur|Roorkee|Guwahati|Hyderabad|"
    r"Indore|Bhubaneswar|Patna|Jodhpur|Gandhinagar|Ropar|Mandi|"
    r"Jammu|Dhanbad|Palakkad|Tirupati|Goa|Bhilai|Dharwad|Jammu|Kashmir))\b",
    re.IGNORECASE,
)


# Decorator characters that sometimes surround section headers
_DECORATOR_RE = re.compile(r"^[=\-_*#~►▸■□\s]+|[=\-_*#~►▸■□\s]+$")

# Core section keywords for fallback partial matching and header overflow detection
_CORE_KEYWORDS_MAP = {
    "experience": re.compile(r"\bexperience\b", re.IGNORECASE),
    "education": re.compile(r"\beducation\b", re.IGNORECASE),
    "skills": re.compile(r"\bskills?\b", re.IGNORECASE),
    "projects": re.compile(r"\bprojects?\b", re.IGNORECASE),
    "summary": re.compile(r"\b(?:summary|objective|profile)\b", re.IGNORECASE),
    "certifications": re.compile(r"\bcertifications?\b", re.IGNORECASE),
    "awards": re.compile(r"\b(?:awards?|honors?|achievements?)\b", re.IGNORECASE),
    "publications": re.compile(r"\bpublications?\b", re.IGNORECASE),
    "volunteer": re.compile(r"\bvolunteer(?:ing)?\b", re.IGNORECASE),
}

ADDITIONAL_TEXT_SECTIONS = ("awards", "publications", "volunteer")

_ADDITIONAL_EXPERIENCE_RE = re.compile(
    r"\W*additional\s+(?:professional\s+|work\s+|relevant\s+)?experience\W*", re.IGNORECASE,
)


class ResumeExtractor:
    """Extracts structured resume JSON from uploaded files — NO LLM CALLS."""

    def __init__(self):
        self.parser = ResumeParser()

    async def extract(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """
        Parse resume file and extract structured JSON using deterministic logic.

        Args:
            file_content: Raw bytes of the uploaded resume
            filename: Original filename for format detection

        Returns:
            Structured resume data as dict
        """
        print(f"[ResumeExtractor] Parsing {filename} (deterministic, no LLM)…")
        if len(file_content) < 30:
            raise ValueError("Could not extract meaningful text from the resume.")
        resume_text = self.parser.parse(file_content, filename)

        if not resume_text or len(resume_text.strip()) < 50:
            raise ValueError("Could not extract meaningful text from resume file.")

        print(f"[ResumeExtractor] Extracted {len(resume_text)} chars of raw text")

        result = self._extract_structured(resume_text)

        print(f"[ResumeExtractor] Done — name: '{result['contact'].get('name', '?')}'")
        print(f"  Experience: {len(result.get('experience', []))} entries")
        print(f"  Education: {len(result.get('education', []))} entries")
        print(f"  Skills: {len(result.get('skills', []))} categories")
        print(f"  Projects: {len(result.get('projects', []))} entries")
        print(f"  Certifications: {len(result.get('certifications', []))} entries")

        return result

    # ─────────────────────────────────────────────────────────────────────────
    # Core extraction pipeline
    # ─────────────────────────────────────────────────────────────────────────

    def _extract_structured(self, text: str) -> Dict[str, Any]:
        """Main deterministic extraction: split into sections, then parse each."""
        lines = text.split("\n")

        # 1. Identify section boundaries
        sections = self._split_sections(lines)

        # 2. Extract contact info from header region
        contact = self._parse_contact(sections.get("header", ""))

        # 3. Parse each section type
        summary = self._clean_summary(sections.get("summary", ""))
        experience = self._parse_experience(sections.get("experience", ""))
        education = self._parse_education(sections.get("education", ""))
        projects = self._parse_projects(sections.get("projects", ""))
        skills = self._parse_skills(sections.get("skills", ""))
        certifications = self._parse_certifications(sections.get("certifications", ""))

        return {
            "contact": contact,
            "summary": summary,
            "experience": experience,
            "education": education,
            "projects": projects,
            "skills": skills,
            "certifications": certifications,
            **{key: sections.get(key, "") for key in ADDITIONAL_TEXT_SECTIONS},
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Section splitting
    # ─────────────────────────────────────────────────────────────────────────

    def _split_sections(self, lines: List[str]) -> Dict[str, str]:
        """Split resume lines into named sections based on header detection."""
        sections: Dict[str, List[str]] = {"header": []}
        current_key = "header"

        for line in lines:
            stripped = line.strip()

            # Skip absolute noise lines
            if _NOISE_RE.match(stripped):
                continue

            if not stripped:
                sections.setdefault(current_key, []).append("")
                continue

            heading, separator, content = stripped.partition(":")
            exact_only = current_key in ADDITIONAL_TEXT_SECTIONS and not (stripped.isupper() or stripped.endswith(":"))
            inline_key = self._match_section_header(heading, exact_only=True) if separator and content.strip() else None
            if inline_key:
                current_key = inline_key
                sections.setdefault(current_key, []).append(content.strip())
                continue

            matched_key = self._match_section_header(stripped, exact_only=exact_only)
            if matched_key:
                current_key = matched_key
                sections.setdefault(current_key, [])
                if _ADDITIONAL_EXPERIENCE_RE.fullmatch(stripped):
                    # _parse_experience needs this to know the previous job has ended
                    sections[current_key].append(stripped)
            else:
                sections.setdefault(current_key, []).append(line)

                # Header overflow guard: if too many lines in header, force section detection
                if current_key == "header" and len([l for l in sections["header"] if l.strip()]) > 15:
                    for idx, hline in enumerate(sections["header"]):
                        hstripped = hline.strip()
                        if not hstripped:
                            continue
                        forced_key = self._force_section_match(hstripped)
                        if forced_key:
                            new_section_lines = sections["header"][idx + 1:]
                            sections["header"] = sections["header"][:idx]
                            current_key = forced_key
                            sections.setdefault(current_key, []).extend(new_section_lines)
                            break

        return {k: "\n".join(v).strip() for k, v in sections.items()}

    def _match_section_header(self, line: str, *, exact_only: bool = False) -> Optional[str]:
        """Return canonical section key if line is a section header, else None."""
        # Strip trailing colon, dots, or whitespace
        clean = line.strip().rstrip(":. \t").strip()

        # Strip leading/trailing decorator characters
        clean = _DECORATOR_RE.sub("", clean).strip()

        # Reject lines that are too long to be headers (likely content)
        if len(clean) > 100:
            return None

        # Reject lines that look like bullet points
        if _BULLET_RE.match(line):
            return None

        # Reject lines that contain emails or phone numbers (contact info lines)
        if _EMAIL_RE.search(clean) or _PHONE_RE.search(clean):
            return None

        # Try matching the clean text (handles ALL-CAPS, Title Case, lower case)
        if _SECTION_FULLMATCH.match(clean):
            # Map back to canonical key
            for key, patterns in SECTION_PATTERNS:
                for pat in patterns:
                    if re.fullmatch(pat, clean, re.IGNORECASE):
                        return key

        # Fallback: partial match for short lines with core keywords
        if not exact_only and len(clean) < 50 and len(clean.split()) <= 8:
            if not _URL_RE.search(clean) and not _DATE_RANGE_RE.search(clean):
                for key, pattern in _CORE_KEYWORDS_MAP.items():
                    if pattern.search(clean):
                        return key

        return None

    def _force_section_match(self, line: str) -> Optional[str]:
        """Force-match a line against core section keywords (used for header overflow)."""
        clean = line.strip().rstrip(":. \t").strip()
        if len(clean) > 60 or len(clean) < 3:
            return None
        if _EMAIL_RE.search(clean) or _PHONE_RE.search(clean):
            return None
        for key, pattern in _CORE_KEYWORDS_MAP.items():
            if pattern.search(clean):
                return key
        return None

    # ─────────────────────────────────────────────────────────────────────────
    # Contact extraction
    # ─────────────────────────────────────────────────────────────────────────

    def _parse_contact(self, header_text: str) -> Dict[str, str]:
        """Extract contact information from the header section."""
        contact = {
            "name": "",
            "email": "",
            "phone": "",
            "website": "",
            "location": "",
            "linkedin": "",
        }

        if not header_text:
            return contact

        # Normalize common inline separators (pipes, bullets) used in contact lines
        # e.g.  "John Doe | john@email.com | (555) 123-4567 | San Jose, CA"
        lines = [l.strip() for l in header_text.split("\n") if l.strip()]

        # ── Name detection ──────────────────────────────────────────────────
        # The name is almost always the FIRST line that is NOT a contact field
        for line in lines[:6]:  # only look in first 6 lines
            # Split by common inline separators to get sub-parts
            parts = re.split(r"\s*[|•·/]\s*", line)
            for part in parts:
                part = part.strip()
                if not part:
                    continue

                # Skip if it contains contact-type info
                if _EMAIL_RE.search(part) or _PHONE_RE.search(part) or _URL_RE.search(part):
                    continue
                # Skip separators / purely symbolic lines
                if all(c in "|-–—•·,/ " for c in part):
                    continue
                # Skip if it looks like a location alone (short, City ST pattern)
                if re.match(r"^[A-Z][a-zA-Z\s]+,\s*[A-Z]{2}$", part) and len(part) < 30:
                    continue
                # Skip obvious section keywords
                if _SECTION_FULLMATCH.match(part):
                    continue

                # If 2-5 words and looks like a proper name -> accept
                words = part.split()
                if 1 < len(words) <= 6 and part[0].isupper():
                    # Filter out lines that are mostly lowercase (probably summaries)
                    upper_ratio = sum(1 for w in words if w and w[0].isupper()) / len(words)
                    if upper_ratio >= 0.5:
                        contact["name"] = part
                        break
            if contact["name"]:
                break

        # ── Email ───────────────────────────────────────────────────────────
        email_match = _EMAIL_RE.search(header_text)
        if email_match:
            extracted_email = email_match.group(0)
            if "REDACTED" not in extracted_email.upper():
                contact["email"] = extracted_email

        # ── Phone ───────────────────────────────────────────────────────────
        phone_match = _PHONE_RE.search(header_text)
        if phone_match:
            extracted_phone = phone_match.group(0).strip()
            if "REDACTED" not in extracted_phone.upper():
                contact["phone"] = extracted_phone

        # ── LinkedIn ────────────────────────────────────────────────────────
        linkedin_match = _LINKEDIN_RE.search(header_text)
        if linkedin_match:
            contact["linkedin"] = linkedin_match.group(0)

        # ── GitHub / Website ────────────────────────────────────────────────
        github_match = _GITHUB_RE.search(header_text)
        if github_match:
            contact["website"] = github_match.group(0)
        else:
            # Look for any URL that isn't LinkedIn, or part of the email address
            for url_match in _URL_RE.finditer(_EMAIL_RE.sub(" ", header_text)):
                url = url_match.group(0)
                if "linkedin.com" not in url.lower() and len(url) > 5:
                    contact["website"] = url
                    break

        # ── Location ────────────────────────────────────────────────────────
        contact["location"] = self._extract_location(lines, contact["email"])

        return contact

    def _extract_location(self, lines: List[str], email: str) -> str:
        """
        Try multiple strategies to extract a location from header lines.
        Handles: "City, State", "City, Country", inline separators, etc.
        """
        # Pattern 1: "City, ST" or "City, ST ZIP" or "City, Country"
        loc_re = re.compile(
            r"([A-Z][a-zA-Z][a-zA-Z\s\-]+,\s*"   # City (at least 2 chars before comma)
            r"(?:[A-Z]{2}(?:\s+\d{5}(?:\-\d{4})?)?|"  # abbreviated state (+ optional zip)
            r"[A-Z][a-zA-Z]+))"                    # or full country/state name
        )

        for line in lines:
            # Try splitting inline separator first to get city/state parts
            # This handles: "john@email.com | (555) 123-4567 | San Francisco, CA"
            segments = re.split(r"\s*[|•·]\s*", line)
            for seg in segments:
                seg = seg.strip()
                # Skip segments that are clearly other contact fields
                if _EMAIL_RE.search(seg) or _PHONE_RE.search(seg):
                    continue
                if _LINKEDIN_RE.search(seg) or _GITHUB_RE.search(seg):
                    continue
                loc_match = loc_re.search(seg)
                if loc_match:
                    candidate = loc_match.group(1).strip()
                    # Sanity: not too long, not a degree or title
                    if len(candidate) < 60 and not _DEGREE_RE.search(candidate):
                        return candidate

        # Pattern 2: Remote / Remote - US / Remote (Country)
        for line in lines:
            remote_match = re.search(r"\bRemote(?:\s*(?:–|—|-)\s*[A-Z][a-zA-Z]+)?\b", line)
            if remote_match:
                return remote_match.group(0).strip()

        return ""

    # ─────────────────────────────────────────────────────────────────────────
    # Summary
    # ─────────────────────────────────────────────────────────────────────────

    def _clean_summary(self, text: str) -> str:
        """Return cleaned summary text, collapsing excessive whitespace."""
        if not text:
            return ""
        # Remove bullet markers from summary (some resumes add them)
        lines = [_BULLET_RE.sub("", l).strip() for l in text.split("\n")]
        cleaned = " ".join(l for l in lines if l)
        return cleaned.strip()

    # ─────────────────────────────────────────────────────────────────────────
    # Experience parsing
    # ─────────────────────────────────────────────────────────────────────────

    def _parse_experience(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse experience section into structured entries.

        Strategy:
        - We scan non-bullet lines for date ranges to mark entry boundaries.
        - The role/company header lines appear either:
          (a) on the SAME line as the date (e.g. "Software Engineer | Google | Jan 2021 – Present")
          (b) on the line(s) IMMEDIATELY BEFORE the date line
          (c) on the line AFTER the date line (less common)
        - We carry the trailing non-bullet, non-date header lines forward so they
          end up in the NEW block when a date line follows them.
        """
        if not text.strip():
            return []

        lines = [l.rstrip() for l in text.split("\n")]
        # Annotated lines: (kind, stripped_content)
        # kind: 'blank' | 'bullet' | 'date' | 'header' | 'content'
        annotated: List[tuple] = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                annotated.append(('blank', ''))
                continue
            if _BULLET_RE.match(stripped):
                annotated.append(('bullet', _BULLET_RE.sub("", stripped).strip()))
                continue
            date_m = _DATE_RANGE_RE.search(stripped)
            if date_m:
                before = stripped[:date_m.start()].strip().rstrip("|–—-,. ")
                after = stripped[date_m.end():].strip().lstrip("|–—-,. ")
                annotated.append(('date', {
                    'date': date_m.group(0).strip(),
                    'before': before,
                    'after': after,
                }))
            else:
                annotated.append(('content', stripped))

        # Build entry blocks by identifying date-anchored entry boundaries
        # Each entry = header_lines + date_info + loc_info + bullet_lines
        entries: List[Dict[str, Any]] = []
        n = len(annotated)
        i = 0

        # Pending header lines (non-bullet, non-date lines that precede a date)
        pending_headers: List[str] = []

        def flush_entry(current_entry: Optional[Dict]) -> None:
            if current_entry and (current_entry.get('dates') or current_entry.get('role') or current_entry.get('company')):
                entries.append(current_entry)

        current_entry: Optional[Dict] = None

        while i < n:
            kind, val = annotated[i]

            if kind == 'blank':
                i += 1
                continue

            if kind == 'bullet':
                if current_entry is None:
                    # Bullets before any entry — skip or create nameless entry
                    i += 1
                    continue
                if val:
                    current_entry['bullets'].append(val)
                i += 1
                continue

            if kind == 'date':
                # ---------- new entry boundary ----------
                flush_entry(current_entry)

                new_entry: Dict[str, Any] = {
                    'company': '',
                    'role': '',
                    'dates': val['date'],
                    'location': val['after'] if val['after'] and len(val['after']) < 60 else '',
                    'bullets': [],
                    '_header_lines': [],
                }

                # The 'before' text on the same date line is header info
                if val['before']:
                    new_entry['_header_lines'].append(val['before'])

                # Prepend any pending header lines collected before this date
                new_entry['_header_lines'] = pending_headers + new_entry['_header_lines']
                pending_headers = []

                # Peek at next non-blank/non-bullet line: if no header info yet
                # and next line is non-date content, it might be role/company
                if not new_entry['_header_lines']:
                    j = i + 1
                    while j < n and annotated[j][0] in ('blank',):
                        j += 1
                    if j < n and annotated[j][0] == 'content':
                        new_entry['_header_lines'].append(annotated[j][1])
                        # Mark that line as consumed
                        annotated[j] = ('blank', '')

                self._assign_role_company(new_entry, new_entry['_header_lines'])
                new_entry.pop('_header_lines', None)
                current_entry = new_entry
                i += 1
                continue

            if kind == 'content' and _ADDITIONAL_EXPERIENCE_RE.fullmatch(val):
                # Bullets straight under this heading belong to no job listed above it
                flush_entry(current_entry)
                current_entry, pending_headers = None, []
                bullets = []
                i += 1
                while i < n and annotated[i][0] in ('blank', 'bullet'):
                    if annotated[i][1]:
                        bullets.append(annotated[i][1])
                    i += 1
                if bullets:
                    entries.append({
                        'company': '', 'role': 'Additional Experience', 'dates': '', 'location': '', 'bullets': bullets,
                    })
                continue

            if kind == 'content':
                # Non-bullet, non-date content line
                # If no current entry, it's a header line for the upcoming entry
                if current_entry is None:
                    pending_headers.append(val)
                else:
                    had_bullets = bool(current_entry.get('bullets'))
                    role_filled = bool(current_entry.get('role') or current_entry.get('company'))

                    if not role_filled:
                        # Still missing header info for current entry
                        if not current_entry.get('_extra_headers'):
                            current_entry['_extra_headers'] = []
                        current_entry['_extra_headers'].append(val)
                        self._assign_role_company(
                            current_entry,
                            current_entry.get('_extra_headers', [])
                        )
                    elif had_bullets and len(val) <= 60:
                        # Short line AFTER bullets — likely start of next entry's header
                        pending_headers.append(val)
                    elif len(val) > 20:
                        # Long descriptive line — treat as implied bullet
                        current_entry['bullets'].append(val)
                i += 1
                continue

            i += 1

        flush_entry(current_entry)

        # Clean up internal keys
        for e in entries:
            e.pop('_extra_headers', None)
            e.pop('_header_lines', None)

        return entries


    def _assign_role_company(self, entry: Dict[str, Any], lines: List[str]) -> None:
        """
        Heuristically assign role and company from the header lines of an entry.
        Common patterns:
        1. "Role Title | Company Name" (single line with inline separator)
        2. "Role Title" then "Company Name" (two separate lines)
        3. "Company Name" then "Role Title" (two separate lines, company first)
        4. "Role Title at Company Name" (using 'at' keyword)
        5. "Role Title, Company Name" (comma-separated)
        6. "Company Name - Role Title" (dash-separated)
        7. "Role Title @ Company Name" (at symbol)
        """
        if not lines:
            return

        # Skip if already filled in
        if entry.get('role') and entry.get('company'):
            return

        # Use module-level pre-compiled patterns
        role_keywords = _ROLE_KEYWORDS_RE
        company_indicators = _COMPANY_INDICATORS_RE

        # Merge lines into a single parse candidate first
        all_lines = [l.strip() for l in lines if l.strip()]
        if not all_lines:
            return

        # ── Attempt 1: inline separators (pipe, em-dash, hyphen, @) ──
        first_line = all_lines[0]
        # More comprehensive separator matching
        sep_parts = re.split(r"\s*(?:[|@]|[–—-](?=\s)|\s+at\s+|\s+with\s+)\s*", first_line, flags=re.IGNORECASE)
        sep_parts = [p.strip() for p in sep_parts if p.strip()]

        if len(sep_parts) >= 2:
            p1, p2 = sep_parts[0], sep_parts[1]
            p1_has_role = role_keywords.search(p1)
            p2_has_role = role_keywords.search(p2)
            p1_has_company = company_indicators.search(p1)
            p2_has_company = company_indicators.search(p2)

            # Clear role/company detection
            if p1_has_role and p2_has_company:
                entry["role"] = p1
                entry["company"] = p2
            elif p2_has_role and p1_has_company:
                entry["role"] = p2
                entry["company"] = p1
            elif p1_has_role and not p2_has_role:
                entry["role"] = p1
                entry["company"] = p2
            elif p2_has_role and not p1_has_role:
                entry["role"] = p2
                entry["company"] = p1
            else:
                # Ambiguous — use heuristics
                # Shorter first part often = role, longer = company
                if len(p1) < len(p2):
                    entry["role"] = p1
                    entry["company"] = p2
                else:
                    entry["role"] = p1
                    entry["company"] = p2

            # Third segment might be location
            if len(sep_parts) >= 3 and not entry.get('location'):
                loc_candidate = sep_parts[2]
                if len(loc_candidate) < 50 and not _DATE_RANGE_RE.search(loc_candidate):
                    entry['location'] = loc_candidate
            return

        # ── Attempt 2: multi-line (first=role or company, second=the other) ──
        if len(all_lines) >= 2:
            l1, l2 = all_lines[0], all_lines[1]
            l1_has_role = role_keywords.search(l1)
            l2_has_role = role_keywords.search(l2)
            l1_has_company = company_indicators.search(l1)
            l2_has_company = company_indicators.search(l2)

            if l1_has_role and l2_has_company:
                entry["role"] = l1
                entry["company"] = l2
            elif l2_has_role and l1_has_company:
                entry["role"] = l2
                entry["company"] = l1
            elif l1_has_role and not l2_has_role:
                entry["role"] = l1
                entry["company"] = l2
            elif l2_has_role and not l1_has_role:
                entry["role"] = l2
                entry["company"] = l1
            else:
                # Both have roles or neither - use position heuristic
                entry["role"] = l1
                entry["company"] = l2

            # Third line might be location
            if len(all_lines) >= 3 and not entry.get('location'):
                extra = all_lines[2]
                if len(extra) < 60 and not _DATE_RANGE_RE.search(extra) and not role_keywords.search(extra):
                    entry['location'] = extra
            return

        # ── Attempt 3: single line — try various separators ──
        l = all_lines[0]
        
        # Try "at" keyword
        at_split = re.split(r"\s+at\s+", l, maxsplit=1, flags=re.IGNORECASE)
        if len(at_split) == 2:
            entry["role"] = at_split[0].strip()
            entry["company"] = at_split[1].strip()
            return

        # Try "with" keyword
        with_split = re.split(r"\s+with\s+", l, maxsplit=1, flags=re.IGNORECASE)
        if len(with_split) == 2:
            entry["role"] = with_split[0].strip()
            entry["company"] = with_split[1].strip()
            return

        # Try comma split
        comma_parts = [p.strip() for p in l.split(",", 1)] if "," in l else [l]
        if len(comma_parts) == 2 and len(comma_parts[1]) > 2:
            c1, c2 = comma_parts
            c1_has_role = role_keywords.search(c1)
            c2_has_company = company_indicators.search(c2)
            if c1_has_role or c2_has_company:
                entry["role"] = c1
                entry["company"] = c2
                return

        # Try dash split for patterns like "Company - Role"
        dash_parts = [p.strip() for p in re.split(r"\s+-\s+", l) if p.strip()]
        if len(dash_parts) >= 2:
            p1, p2 = dash_parts[0], dash_parts[1]
            p1_has_role = role_keywords.search(p1)
            p2_has_role = role_keywords.search(p2)
            p1_has_company = company_indicators.search(p1)
            p2_has_company = company_indicators.search(p2)
            
            if p1_has_role and not p2_has_role:
                entry["role"] = p1
                entry["company"] = p2
                return
            elif p2_has_role and not p1_has_role:
                entry["role"] = p2
                entry["company"] = p1
                return
            elif p1_has_company and not p2_has_company:
                entry["company"] = p1
                entry["role"] = p2
                return
            elif p2_has_company and not p1_has_company:
                entry["company"] = p2
                entry["role"] = p1
                return

        # Last resort: single value, assume it's the role
        entry["role"] = l

    # ─────────────────────────────────────────────────────────────────────────
    # Education parsing
    # ─────────────────────────────────────────────────────────────────────────

    def _parse_education(self, text: str) -> List[Dict[str, Any]]:
        """Parse education section into structured entries using pending_headers pattern."""
        if not text.strip():
            return []

        lines = [l.rstrip() for l in text.split("\n")]
        entries: List[Dict[str, Any]] = []
        pending_headers: List[str] = []
        current_entry: Optional[Dict] = None

        def flush_edu(e: Optional[Dict]) -> None:
            if e and (e.get('institution') or e.get('degree') or e.get('dates')):
                entries.append(e)

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            is_bullet = bool(_BULLET_RE.match(stripped))
            date_m = _DATE_RANGE_RE.search(stripped)
            gpa_m = _GPA_RE.search(stripped)
            year_m = _EDUCATION_YEAR_RE.search(stripped) if not date_m else None

            if is_bullet:
                bullet_text = _BULLET_RE.sub("", stripped).strip()
                if bullet_text:
                    if current_entry is not None:
                        current_entry['details'].append(bullet_text)
                    else:
                        pending_headers.append(stripped)
                continue

            if date_m or year_m:
                # Date line triggers a new/current entry
                match = date_m or year_m
                date_str = date_m.group(0) if date_m else year_m.group(1)
                rest = stripped[:match.start()].strip().rstrip("|–—-, ")
                after = stripped[match.end():].strip().lstrip("|–—-, ")
                flush_edu(current_entry)
                entry_lines = pending_headers + [part for part in (rest, after) if part]
                if gpa_m:
                    entry_lines.append(gpa_m.group(0))
                current_entry = self._parse_education_block([date_str, *entry_lines]) or {
                    'institution': '', 'degree': '', 'gpa': '', 'details': [],
                }
                current_entry['dates'] = date_str
                pending_headers = []
                continue

            # Non-bullet, non-date content
            if gpa_m:
                if current_entry is not None and not current_entry['gpa']:
                    current_entry['gpa'] = gpa_m.group(1).strip()

            if current_entry is None:
                # Before any date — accumulate per-entry headers
                pending_headers.append(stripped)
            else:
                # After date line — additional degree/institution info or details
                if gpa_m and len(stripped) < 30:
                    pass  # already handled gpa above
                else:
                    self._assign_institution_degree(current_entry, [stripped])

        flush_edu(current_entry)
        flush_edu(self._parse_education_block(pending_headers))
        return entries

    def _parse_education_block(self, block: List[str]) -> Optional[Dict[str, Any]]:
        """[Legacy] Parse a single education block — kept for compatibility."""
        entry: Dict[str, Any] = {
            "institution": "", "degree": "",
            "dates": "", "gpa": "", "details": [],
        }
        non_bullet_lines: List[str] = []
        for line in block:
            stripped = line.strip()
            if not stripped:
                continue
            gpa_m = _GPA_RE.search(stripped)
            if gpa_m and not entry["gpa"]:
                entry["gpa"] = gpa_m.group(1).strip()
            if _BULLET_RE.match(stripped):
                bullet_text = _BULLET_RE.sub("", stripped).strip()
                if bullet_text:
                    entry["details"].append(bullet_text)
                continue
            date_m = _DATE_RANGE_RE.search(stripped)
            if date_m and not entry["dates"]:
                entry["dates"] = date_m.group(0).strip()
                rest = stripped[:date_m.start()].strip().rstrip("|–—-, ")
                if rest:
                    non_bullet_lines.append(rest)
                continue
            non_bullet_lines.append(stripped)
        self._assign_institution_degree(entry, non_bullet_lines)
        if not entry["institution"] and not entry["degree"] and not entry["dates"]:
            return None
        return entry

    def _assign_institution_degree(self, entry: Dict[str, Any], lines: List[str]) -> None:
        """Assign institution and degree from header lines with improved detection."""
        # Use module-level pre-compiled patterns
        institution_indicators = _INSTITUTION_INDICATORS_RE
        uni_abbreviations = _UNI_ABBREVIATIONS_RE

        for line in lines:
            stripped = line.strip()
            if len(stripped) < 2:
                continue
                
            gpa_only = bool(_GPA_RE.match(stripped))
            if gpa_only:
                continue

            degree_match = _DEGREE_RE.search(stripped)
            institution_match = institution_indicators.search(stripped)
            uni_abbr_match = uni_abbreviations.search(stripped)

            # Clear institution detection
            if (institution_match or uni_abbr_match) and not entry["institution"]:
                entry["institution"] = stripped
            # Clear degree detection
            elif degree_match and not entry["degree"]:
                entry["degree"] = stripped
            # If we have institution but no degree, and this line looks like a degree
            elif entry["institution"] and not entry["degree"]:
                if degree_match or any(kw in stripped.lower() for kw in 
                    ['bachelor', 'master', 'phd', 'doctorate', 'degree', 
                     'program', 'major', 'concentration', 'field']):
                    entry["degree"] = stripped
                elif len(stripped) > 5 and not _DATE_RANGE_RE.search(stripped):
                    # Could be a program name or field of study
                    entry["degree"] = stripped
            # If we have degree but no institution, and this looks like an institution
            elif entry["degree"] and not entry["institution"]:
                if institution_match or uni_abbr_match or any(kw in stripped.lower() 
                    for kw in ['university', 'college', 'school', 'institute']):
                    entry["institution"] = stripped
            else:
                # Extra details - filter out dates and very short lines
                if len(stripped) > 5 and not _DATE_RANGE_RE.search(stripped) and not _GPA_RE.search(stripped):
                    # Avoid duplicates
                    if stripped not in entry.get("details", []):
                        entry["details"].append(stripped)

    # ─────────────────────────────────────────────────────────────────────────
    # Projects parsing
    # ─────────────────────────────────────────────────────────────────────────

    def _parse_projects(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse projects section into structured entries.

        A new project starts when we encounter a non-bullet line that:
        - Is reasonably short (< 100 chars)
        - Does NOT look like a continuation of the previous description
        - AND is followed by bullets OR technology mentions
        """
        if not text.strip():
            return []

        lines = [l.rstrip() for l in text.split("\n")]
        entries: List[Dict[str, Any]] = []
        current: Optional[Dict[str, Any]] = None

        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            i += 1

            if not stripped:
                continue

            is_bullet = bool(_BULLET_RE.match(stripped))

            if is_bullet:
                if current is None:
                    # No current project — create one with empty name
                    current = {"name": "", "description": "", "technologies": "", "bullets": []}
                bullet_text = _BULLET_RE.sub("", stripped).strip()
                if bullet_text:
                    current["bullets"].append(bullet_text)
                continue

            # Non-bullet line — is it a new project header?
            if self._is_project_header(stripped, current):
                if current and (current["bullets"] or current["description"] or current["name"]):
                    entries.append(current)

                # Parse project name and optional technologies (split by |, –, :)
                tech_split = re.split(r"\s*(?:[|–—]|:(?!\d))\s*", stripped, maxsplit=1)
                name = tech_split[0].strip()
                tech = tech_split[1].strip() if len(tech_split) > 1 else ""

                current = {
                    "name": name,
                    "description": "",
                    "technologies": tech,
                    "bullets": [],
                }
            else:
                # Continuation line — description or extra tech info
                if current is None:
                    current = {"name": "", "description": "", "technologies": "", "bullets": []}

                if not current["description"]:
                    current["description"] = stripped
                elif not current["technologies"] and len(stripped) < 120:
                    current["technologies"] = stripped
                else:
                    # Long line — treat as bullet without marker
                    if len(stripped) > 20:
                        current["bullets"].append(stripped)

        if current and (current["bullets"] or current["description"] or current["name"]):
            entries.append(current)

        return entries

    def _is_project_header(self, line: str, current: Optional[Dict]) -> bool:
        """Determine if a non-bullet line should start a new project entry."""
        # If no current entry, it IS a new project header
        if current is None:
            return True

        # Very long lines are likely descriptions, not headers
        if len(line) > 100:
            return False

        # Lines that look like technology stacks (lots of commas, tech words) are descriptions
        comma_count = line.count(",")
        if comma_count >= 3:
            return False

        # If current entry has no name yet, this fills the name slot
        if not current["name"]:
            return False

        # If current entry has a name but no bullets/description yet,
        # this is probably a description line, not a new project
        if current["name"] and not current["bullets"] and not current["description"]:
            return False

        # If the current entry is "complete" (has name + bullets), assume new project
        if current["name"] and (current["bullets"] or current["description"]):
            return True

        return False

    # ─────────────────────────────────────────────────────────────────────────
    # Certifications parsing
    # ─────────────────────────────────────────────────────────────────────────

    def _parse_certifications(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse certifications section into structured entries.

        Handles formats like:
        - "Certification Name"
        - "Certification Name | Issuer | 2023"
        - "Certification Name, Issuer, Date"
        - "Certification Name — Issued by Issuer, 2023"
        - "Certification Name (2023)"
        - Lines with credential IDs: "Credential ID: XYZ123"
        """
        if not text.strip():
            return []

        certifications: List[Dict[str, Any]] = []
        lines = [l.strip() for l in text.split("\n") if l.strip()]

        # Regexes for extracting date and credential id
        date_re = re.compile(
            r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
            r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)?"
            r"\s*\d{4}\b",
            re.IGNORECASE,
        )
        credential_re = re.compile(
            r"\bcredential\s*(?:(?:id\b|#|no\.?)\s*[:\-]?|:)\s*([A-Za-z0-9-]+)",
            re.IGNORECASE,
        )
        issued_re = re.compile(
            r"\b(?:issued\s+by\b|issuer\b|provider\b|by\b)\s*[:\-]?\s*(.+?)(?=\s*[|,]|$)",
            re.IGNORECASE,
        )

        for line in lines:
            # Remove leading bullet markers
            line = _BULLET_RE.sub("", line).strip()
            if not line:
                continue

            entry: Dict[str, Any] = {
                "name": "",
                "issuer": "",
                "date": "",
                "credential_id": "",
            }

            # Extract credential ID if present
            cred_m = credential_re.search(line)
            if cred_m:
                entry["credential_id"] = cred_m.group(1).strip()
                line = (line[: cred_m.start()] + line[cred_m.end():]).strip()

            # Extract issuer from "Issued by X" pattern
            issued_m = issued_re.search(line)
            if issued_m:
                entry["issuer"] = issued_m.group(1).strip().rstrip(",|").strip()
                line = (line[: issued_m.start()] + line[issued_m.end():]).strip()

            # Extract date — look for year pattern
            date_m = date_re.search(line)
            if date_m:
                entry["date"] = date_m.group(0).strip()
                line = (line[: date_m.start()] + line[date_m.end():]).strip()
                # Clean up empty parentheses left after date extraction e.g. "()"
                line = re.sub(r"\(\s*\)", "", line).strip()

            # Strip trailing/leading separator punctuation left after extractions
            line = line.strip("|,—–- \t")

            # If line contains " | " or " — " separators, split for name + issuer
            if not entry["issuer"] and "|" in line:
                parts = [p.strip() for p in line.split("|")]
                entry["name"] = parts[0]
                if len(parts) > 1:
                    entry["issuer"] = parts[1]
                if len(parts) > 2 and not entry["date"]:
                    entry["date"] = parts[2]
            elif not entry["issuer"] and re.search(r"\s[—–-]\s", line):
                parts = re.split(r"\s[—–-]\s", line, maxsplit=1)
                entry["name"] = parts[0].strip()
                if len(parts) > 1:
                    entry["issuer"] = parts[1].strip()
            else:
                entry["name"] = line.strip()

            # Final cleanup — only strip separator chars, preserve parentheses in names
            entry["name"] = entry["name"].strip("|,—–- \t")
            entry["issuer"] = entry["issuer"].strip("|,—–- \t")

            if entry["name"]:
                certifications.append(entry)
            elif certifications:
                for field in ("issuer", "date", "credential_id"):
                    if entry[field]:
                        certifications[-1][field] = entry[field]

        return certifications

    # ─────────────────────────────────────────────────────────────────────────
    # Skills parsing
    # ─────────────────────────────────────────────────────────────────────────

    def _parse_skills(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse skills section into categorized groups with improved detection.

        Handles:
        - "Category: item1, item2, item3" (labeled categories)
        - "Category - item1, item2, item3" (dash-separated)
        - "Category | item1 | item2" (pipe-separated)
        - "item1, item2, item3" (flat skill lists)
        - "item1 | item2 | item3" (pipe-separated)
        - "item1 • item2 • item3" (bullet-separated)
        - "item1   item2   item3" (whitespace-separated, wide columns)
        - Multi-line category blocks
        """
        if not text.strip():
            return []

        # Common skill category keywords to auto-detect
        known_categories = {
            'languages': ['languages', 'programming languages', 'coding languages', 'dev languages'],
            'frameworks': ['frameworks', 'libraries', 'frameworks & libraries', 'frameworks/libraries'],
            'databases': ['databases', 'database', 'db', 'data stores', 'storage'],
            'tools': ['tools', 'software', 'applications', 'devtools', 'dev tools'],
            'platforms': ['platforms', 'operating systems', 'os', 'cloud platforms', 'cloud'],
            'methodologies': ['methodologies', 'processes', 'practices', 'approaches'],
            'soft skills': ['soft skills', 'interpersonal', 'communication', 'leadership'],
            'languages_spoken': ['languages spoken', 'spoken languages', 'fluent in', 'proficiency'],
        }

        skills: List[Dict[str, Any]] = []
        lines = text.split("\n")
        current_category: Optional[str] = None
        pending_items: List[str] = []

        def flush_pending():
            """Add pending items to skills list."""
            nonlocal pending_items, current_category
            if pending_items:
                # Try to auto-detect category from items if not set
                cat = current_category or self._auto_detect_skill_category(pending_items)
                
                # Check if we should extend existing category
                existing = None
                for s in skills:
                    if s["category"].lower() == cat.lower():
                        existing = s
                        break
                
                if existing:
                    existing["items"].extend(pending_items)
                else:
                    skills.append({"category": cat, "items": pending_items[:]})
                
                pending_items = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                # Empty line might signal category break
                if pending_items:
                    flush_pending()
                    current_category = None
                continue

            # Remove leading bullet markers
            stripped = _BULLET_RE.sub("", stripped).strip()
            if not stripped:
                continue

            # Pattern 1: "Category: item1, item2, item3" (colon)
            colon_match = re.match(r"^([^:]{2,50}):\s*(.+)$", stripped)
            if colon_match:
                flush_pending()
                current_category = colon_match.group(1).strip()
                items_str = colon_match.group(2).strip()
                pending_items = self._split_skill_items(items_str)
                continue

            # Pattern 2: "Category - item1, item2, item3" (dash)
            dash_match = re.match(r"^([^-]{2,50})\s+-\s+(.+)$", stripped)
            if dash_match and len(dash_match.group(2).strip()) > 3:
                potential_cat = dash_match.group(1).strip()
                # Verify it looks like a category (not just random text)
                if any(keyword in potential_cat.lower() for keyword in 
                       ['skills', 'languages', 'frameworks', 'tools', 'technologies', 'platforms']):
                    flush_pending()
                    current_category = potential_cat
                    items_str = dash_match.group(2).strip()
                    pending_items = self._split_skill_items(items_str)
                    continue

            # Pattern 3: "Category | item1 | item2" (pipe with category detection)
            if "|" in stripped:
                parts = [p.strip() for p in stripped.split("|")]
                if parts:
                    # Check if first part looks like a category
                    first = parts[0]
                    if len(first) < 30 and any(keyword in first.lower() for keyword in
                          ['skills', 'languages', 'frameworks', 'tools', 'database', 'platform']):
                        flush_pending()
                        current_category = first
                        if len(parts) > 1:
                            # Rest are items
                            for part in parts[1:]:
                                items = self._split_skill_items(part)
                                pending_items.extend(items)
                        continue
                    else:
                        # All parts are items
                        items = self._split_skill_items(stripped)
                        pending_items.extend(items)
                        continue

            # No explicit category marker — treat as items
            items = self._split_skill_items(stripped)
            if items:
                pending_items.extend(items)

        # Flush any remaining items
        flush_pending()

        # Clean up and deduplicate
        for s in skills:
            # Remove empty items and very short items
            s["items"] = [i for i in s["items"] if i and len(i) > 1]
            # Deduplicate
            seen = set()
            deduped = []
            for item in s["items"]:
                lower = item.lower()
                if lower not in seen:
                    seen.add(lower)
                    deduped.append(item)
            s["items"] = deduped

        # If no skills detected but we have content, create a default category
        if not skills and text.strip():
            items = self._split_skill_items(text)
            if items:
                skills.append({"category": "Skills", "items": items})

        return skills

    def _auto_detect_skill_category(self, items: List[str]) -> str:
        """Auto-detect skill category based on items content."""
        if not items:
            return "Skills"
        
        # Programming languages
        lang_keywords = ['python', 'javascript', 'typescript', 'java', 'c++', 'c#', 'ruby', 
                        'php', 'swift', 'kotlin', 'go', 'rust', 'scala', 'perl', 'r', 'matlab',
                        'sql', 'bash', 'shell', 'powershell', 'html', 'css']
        # Frameworks
        framework_keywords = ['react', 'angular', 'vue', 'django', 'flask', 'spring', 
                             'express', 'next', 'nuxt', 'rails', 'laravel', 'symfony',
                             'tensorflow', 'pytorch', 'keras', 'scikit', 'pandas', 'numpy']
        # Databases
        db_keywords = ['mysql', 'postgresql', 'mongo', 'redis', 'sqlite', 'oracle', 
                      'dynamodb', 'cassandra', 'elasticsearch', 'firebase']
        # Cloud/Tools
        cloud_keywords = ['aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins', 
                         'git', 'github', 'gitlab', 'terraform', 'ansible', 'circleci',
                         'travis', 'github actions']
        
        item_text = ' '.join(i.lower() for i in items)
        
        lang_count = sum(1 for kw in lang_keywords if kw in item_text)
        framework_count = sum(1 for kw in framework_keywords if kw in item_text)
        db_count = sum(1 for kw in db_keywords if kw in item_text)
        cloud_count = sum(1 for kw in cloud_keywords if kw in item_text)
        
        counts = [
            ('Languages', lang_count),
            ('Frameworks & Libraries', framework_count),
            ('Databases', db_count),
            ('Tools & Platforms', cloud_count),
        ]
        
        best = max(counts, key=lambda x: x[1])
        if best[1] > 0:
            return best[0]
        
        return "Skills"

    def _split_skill_items(self, text: str) -> List[str]:
        """Split a skill item string by common delimiters with improved detection."""
        if not text or not text.strip():
            return []
            
        text = text.strip()
        
        # Count potential delimiters
        comma_count = text.count(",")
        pipe_count = text.count("|")
        bullet_count = text.count("•") + text.count("·") + text.count("")
        semicolon_count = text.count(";")
        slash_count = text.count("/")
        
        items = []
        
        # Choose delimiter based on frequency
        if comma_count >= 1:
            items = re.split(r",\s*", text)
        elif pipe_count >= 1:
            items = re.split(r"\s*\|\s*", text)
        elif bullet_count >= 2:
            items = re.split(r"\s*[•·]\s*", text)
        elif semicolon_count >= 1:
            items = re.split(r";\s*", text)
        elif slash_count >= 2:
            # Only split on slash if it looks like a separator, not part of a term
            items = re.split(r"\s*/\s*", text)
        else:
            # Check for tab or multiple spaces (common in table-like layouts)
            if "\t" in text:
                items = text.split("\t")
            elif "  " in text and len(text) > 30:
                # Multiple spaces might indicate columnar layout
                # Split on 2+ spaces
                items = re.split(r"\s{2,}", text)
            else:
                items = [text]

        # Clean and filter items
        cleaned = []
        for item in items:
            item = item.strip()
            # Remove leading bullet markers
            item = _BULLET_RE.sub("", item).strip()
            # Skip empty, too short, or pure numeric items
            if item and len(item) > 1 and not item.isdigit():
                # Skip obvious non-skills (dates, locations, etc.)
                if not _DATE_RANGE_RE.search(item) and len(item) < 100:
                    cleaned.append(item)
                    
        return cleaned
