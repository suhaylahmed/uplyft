"""
Enhanced Matcher service - orchestrates resume-job analysis using OpenAI
with structured gap detection and catalog enrichment.
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional

from app.services.openai_client import OpenAIClient
from app.services.prompt_builder import PromptBuilder
from app.services.gap_catalog import (
    lookup_skill,
    is_credible_url,
    CatalogResource,
    CatalogCertification,
)
from app.services.enhanced_gap_catalog import (
    lookup_skill as enhanced_lookup_skill,
    is_credible_url as enhanced_is_credible_url,
    get_catalog_stats,
)
from app.services.enhanced_gap_analyzer import (
    EnhancedGapAnalyzer,
    analyze_gaps,
    GapConfig,
)
from app.services.skill_validator import validate_missing_skills, categorize_keywords
from app.schemas.models import MatchResult, GapAnalysis

logger = logging.getLogger(__name__)

# Each analysis call takes 10-20s. A rare slow one should not hold up the rest of the result.
CALL_TIMEOUT_SECONDS = 30


class MatcherService:
    """Service for matching resumes against job postings with enhanced gap analysis"""

    def __init__(self):
        self.llm_client = OpenAIClient()
        self.prompt_builder = PromptBuilder()
        self.gap_analyzer = EnhancedGapAnalyzer()

    async def analyze(self, resume_text: str, job_text: str) -> MatchResult:
        """
        Analyze resume against job description using enhanced gap analysis.

        Args:
            resume_text: Cleaned resume content
            job_text: Cleaned job description

        Returns:
            MatchResult with analysis and enriched recommendations
        """
        # The gap analysis and the application material are independent, so run them
        # together and keep whichever succeeds.
        async def call(prompt: str) -> Dict[str, Any]:
            response = await asyncio.wait_for(self.llm_client.generate(prompt), CALL_TIMEOUT_SECONDS)
            if not isinstance(response, dict):
                raise ValueError("Invalid response format from LLM")
            return response

        gaps, application = await asyncio.gather(
            call(self.prompt_builder.build_matching_prompt(resume_text, job_text)),
            call(self.prompt_builder.build_application_prompt(resume_text, job_text)),
            return_exceptions=True,
        )
        for name, outcome in (("gap analysis", gaps), ("cover letter", application)):
            if isinstance(outcome, BaseException):
                logger.warning("Tailor %s unavailable: %s", name, type(outcome).__name__)
        if isinstance(gaps, BaseException) and isinstance(application, BaseException):
            raise gaps
        response = {"match_score": 0}
        if not isinstance(gaps, BaseException):
            response.update(gaps)
        if not isinstance(application, BaseException):
            for key in ("cover_letter", "interview_questions"):
                response[key] = application.get(key) or response.get(key) or ""
            response["interview_questions"] = response["interview_questions"] or []

        # Parse and enrich response
        result = self._parse_response(response, resume_text, job_text)

        return result

    # ── Enhanced gap analysis with catalog + LLM hybrid ────────────────────

    def _parse_response(
        self, 
        response: Dict[str, Any],
        resume_text: Optional[str] = None,
        job_text: Optional[str] = None,
    ) -> MatchResult:
        """
        Parse LLM response into MatchResult, enriching gap analysis
        with structured extraction and curated catalog data.
        """
        try:
            gap_data = response.get("gap_analysis", {})
            missing_skills_raw = response.get("missing_skills", [])

            # ── Validate missing skills against actual resume text ─────────
            # Removes false positives where LLM flagged skills already in resume
            if resume_text and missing_skills_raw:
                missing_skills_raw = validate_missing_skills(missing_skills_raw, resume_text)

            # Use enhanced gap analyzer if we have resume and job text
            if resume_text and job_text:
                enhanced_gaps = analyze_gaps(
                    resume_text=resume_text,
                    job_description=job_text,
                    llm_gaps=gap_data,
                )
                
                # Convert to schema format
                gap_analysis = GapAnalysis(
                    skills=enhanced_gaps.get("skills", []),
                    certifications=enhanced_gaps.get("certifications", []),
                    projects=enhanced_gaps.get("projects", []),
                    resources=enhanced_gaps.get("resources", []),
                )
            else:
                # Fallback to legacy enrichment
                gap_analysis = self._legacy_enrich_gap_analysis(gap_data, missing_skills_raw)

            # ── Interview questions ──────────────────────────────────
            questions_data = response.get("interview_questions", [])
            processed_questions = []
            for q in questions_data:
                if isinstance(q, dict):
                    processed_questions.append({
                        "question": q.get("question", ""),
                        "category": q.get("category", "Technical"),
                        "skill": q.get("skill", ""),
                    })

            # ── Match score ──────────────────────────────────────────
            match_score = response.get("match_score", 0)
            if not isinstance(match_score, int) or match_score < 0 or match_score > 100:
                match_score = 0
            
            # Validate and correct match_score based on actual skill counts
            # Formula: (matched / (matched + missing)) * 100
            matched_skills = response.get("matched_skills", [])
            missing_skills = missing_skills_raw
            
            total_skills = len(matched_skills) + len(missing_skills)
            if total_skills > 0:
                calculated_score = round((len(matched_skills) / total_skills) * 100)
                
                # If LLM score deviates significantly from calculated score, use calculated
                # Allow 5-point tolerance for rounding differences
                if abs(match_score - calculated_score) > 5:
                    import logging
                    logging.getLogger(__name__).warning(
                        f"Correcting match_score: LLM returned {match_score}, "
                        f"but calculated {calculated_score} from "
                        f"{len(matched_skills)} matched / {len(missing_skills)} missing"
                    )
                    match_score = calculated_score

            result = MatchResult(
                match_score=match_score,
                matched_skills=response.get("matched_skills", []),
                missing_skills=missing_skills_raw,
                gap_analysis=gap_analysis,
                ats_keywords=response.get("ats_keywords", []),
                resume_rewrite=response.get("resume_rewrite", ""),
                cover_letter=response.get("cover_letter", ""),
                interview_questions=processed_questions,
            )

            return result
        except Exception as e:
            raise ValueError(f"Failed to parse response: {str(e)}")

    def _legacy_enrich_gap_analysis(
        self, 
        gap_data: Dict, 
        missing_skills: List[str]
    ) -> GapAnalysis:
        """Legacy enrichment method (fallback)."""
        # ── Enrich each gap category ─────────────────────────────
        skills_enriched = self._enrich_skills(gap_data.get("skills", []))
        certs_enriched = self._enrich_certifications(gap_data.get("certifications", []))
        projects_enriched = self._enrich_projects(gap_data.get("projects", []))
        resources_enriched = self._enrich_resources(
            gap_data.get("resources", []),
            missing_skills,
        )

        return GapAnalysis(
            skills=skills_enriched,
            certifications=certs_enriched,
            projects=projects_enriched,
            resources=resources_enriched,
        )

    # ── Catalog enrichment helpers (legacy) ───────────────────────────────

    @staticmethod
    def _enrich_skills(llm_skills: List[Dict]) -> List[Dict]:
        """Merge LLM skill gaps with catalog metadata."""
        enriched = []
        for item in llm_skills:
            if isinstance(item, str):
                item = {"skill": item}
            if not isinstance(item, dict):
                continue
            skill_name = item.get("skill", item.get("name", ""))
            if not skill_name:
                continue

            catalog = lookup_skill(skill_name)
            entry = {
                "skill": skill_name,
                "tier": item.get("tier", catalog.tier if catalog else "core"),
                "priority": item.get("priority", "High"),
                "why": item.get("why", ""),
            }
            enriched.append(entry)
        return enriched

    @staticmethod
    def _enrich_certifications(llm_certs: List[Dict]) -> List[Dict]:
        """Enrich LLM certs with catalog URLs and metadata."""
        enriched = []
        seen_names = set()
        for item in llm_certs:
            if isinstance(item, str):
                item = {"name": item}
            if not isinstance(item, dict):
                continue
            name = item.get("name", "")
            if not name or name.lower() in seen_names:
                continue
            seen_names.add(name.lower())

            entry = {
                "name": name,
                "provider": item.get("provider", ""),
                "url": item.get("url", ""),
                "time_to_complete": item.get("time_to_complete", ""),
                "cost": item.get("cost", "paid"),
                "why": item.get("why", item.get("impact", "")),
            }
            # Validate URL credibility
            if entry["url"] and not is_credible_url(entry["url"]):
                entry["url"] = ""  # Strip non-credible URLs
            enriched.append(entry)
        return enriched

    @staticmethod
    def _enrich_projects(llm_projects: List[Dict]) -> List[Dict]:
        """Enrich LLM projects with catalog project ideas where available."""
        enriched = []
        for item in llm_projects:
            if isinstance(item, str):
                item = {"name": item}
            if not isinstance(item, dict):
                continue
            name = item.get("name", "")
            if not name:
                continue
            entry = {
                "name": name,
                "description": item.get("description", ""),
                "skills_demonstrated": item.get("skills_demonstrated", []),
                "tools": item.get("tools", []),
                "time_estimate": item.get("time_estimate", ""),
                "why": item.get("why", ""),
            }
            enriched.append(entry)
        return enriched

    @staticmethod
    def _enrich_resources(llm_resources: List[Dict], missing_skills: List[str]) -> List[Dict]:
        """
        Merge LLM resources with curated catalog resources.
        Adds catalog resources for any missing skills that have them.
        Strips resources with non-credible URLs.
        """
        enriched = []
        seen_urls = set()

        # 1. First, add catalog resources for each missing skill
        for skill_name in missing_skills:
            catalog = lookup_skill(skill_name)
            if catalog:
                for res in catalog.resources:
                    if res.url and res.url not in seen_urls:
                        seen_urls.add(res.url)
                        enriched.append({
                            "name": res.name,
                            "url": res.url,
                            "resource_type": res.resource_type,
                            "provider": res.provider,
                            "cost": res.cost,
                            "why": res.why or f"Official resource for {skill_name}",
                        })

        # 2. Then layer in LLM-generated resources, skipping duplicates
        for item in llm_resources:
            if isinstance(item, str):
                item = {"name": item}
            if not isinstance(item, dict):
                continue
            name = item.get("name", item.get("title", ""))
            url = item.get("url", "")
            if not name:
                continue
            # Skip non-credible URLs
            if url and not is_credible_url(url):
                url = ""
            if url and url in seen_urls:
                continue
            if url:
                seen_urls.add(url)
            enriched.append({
                "name": name,
                "url": url,
                "resource_type": item.get("resource_type", item.get("type", "course")),
                "provider": item.get("provider", ""),
                "cost": item.get("cost", "free"),
                "why": item.get("why", ""),
            })

        return enriched


# ─── Helper Functions ────────────────────────────────────────────────────────

def get_gap_analysis_summary() -> Dict[str, Any]:
    """Get summary of gap analysis capabilities."""
    return {
        "catalog_stats": get_catalog_stats(),
        "config": {
            "min_skills": GapConfig.MIN_SKILLS,
            "max_skills": GapConfig.MAX_SKILLS,
            "min_certifications": GapConfig.MIN_CERTIFICATIONS,
            "max_certifications": GapConfig.MAX_CERTIFICATIONS,
            "min_projects": GapConfig.MIN_PROJECTS,
            "max_projects": GapConfig.MAX_PROJECTS,
            "min_resources": GapConfig.MIN_RESOURCES,
            "max_resources": GapConfig.MAX_RESOURCES,
        },
        "features": [
            "Structured extraction of JD and resume requirements",
            "Diff-based gap detection",
            "Catalog + LLM hybrid recommendations",
            "Count validation and enforcement",
            "Priority-based ranking",
            "URL credibility validation",
            "2026-relevant resource curation",
        ],
    }


__all__ = [
    "MatcherService",
    "get_gap_analysis_summary",
]
