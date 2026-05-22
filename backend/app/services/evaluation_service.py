"""
7-block job evaluation service.
Orchestrates LLM calls to produce a comprehensive evaluation of
how well a user's resume matches a job description.
"""

import logging
from typing import Optional, Dict, Any

from app.services.openai_client import OpenAIClient
from app.services.archetype_service import ArchetypeService
from app.services import evaluation_prompts as prompts

logger = logging.getLogger(__name__)


class EvaluationService:
    """Orchestrates the 7-block job evaluation."""

    def __init__(self):
        self.openai = OpenAIClient()
        self.archetype_service = ArchetypeService()

    async def evaluate_block_a(self, jd_text: str) -> Dict[str, Any]:
        """Block A: Role Summary with archetype detection."""
        system, user = prompts.block_a_prompt(jd_text)
        try:
            result = await self.openai.generate(
                prompt=f"{system}\n\n{user}",
                response_schema={
                    "type": "object",
                    "properties": {
                        "archetype": {"type": "string"},
                        "domain": {"type": "string"},
                        "function": {"type": "string"},
                        "seniority": {"type": "string"},
                        "remote_policy": {"type": "string"},
                        "team_size": {"type": "string"},
                        "one_liner": {"type": "string"},
                    },
                    "required": ["archetype", "domain", "function", "seniority", "one_liner"],
                },
                temperature=0.1,
            )
            valid_archetypes = {
                "PLATFORM_INFRA", "AGENTIC_ML", "PRODUCT_MANAGEMENT",
                "SOLUTIONS_ARCHITECT", "FIELD_DEVELOPER_ENGINEER", "TRANSFORMATION",
            }
            if result.get("archetype") not in valid_archetypes:
                result["archetype"] = self.archetype_service.detect_archetype_from_keywords(jd_text)
            return result
        except Exception as e:
            logger.warning(f"Block A LLM failed, using keyword detection: {e}")
            archetype = self.archetype_service.detect_archetype_from_keywords(jd_text)
            return {
                "archetype": archetype,
                "domain": "Unknown",
                "function": "Unknown",
                "seniority": "Unknown",
                "one_liner": "Could not analyze — using keyword-based archetype detection",
            }

    async def evaluate_block_b(self, jd_text: str, resume_text: str, archetype: str) -> Dict[str, Any]:
        """Block B: Resume Match — requirement-to-evidence mapping."""
        system, user = prompts.block_b_prompt(jd_text, resume_text, archetype)
        try:
            return await self.openai.generate(
                prompt=f"{system}\n\n{user}",
                response_schema={
                    "type": "object",
                    "properties": {
                        "matches": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "requirement": {"type": "string"},
                                    "resume_evidence": {"type": "string"},
                                    "match_strength": {"type": "string"},
                                    "mitigation": {"type": "string"},
                                },
                                "required": ["requirement", "match_strength"],
                            },
                        },
                        "hard_blockers": {"type": "array", "items": {"type": "string"}},
                        "nice_to_haves": {"type": "array", "items": {"type": "string"}},
                        "overall_fit": {"type": "string"},
                    },
                    "required": ["matches", "overall_fit"],
                },
                temperature=0.1,
            )
        except Exception as e:
            logger.error(f"Block B failed: {e}")
            return {"matches": [], "hard_blockers": [], "nice_to_haves": [], "overall_fit": "unknown"}

    async def evaluate_block_c(self, jd_text: str, resume_text: str, archetype: str) -> Dict[str, Any]:
        """Block C: Level & Strategy."""
        system, user = prompts.block_c_prompt(jd_text, resume_text, archetype)
        try:
            return await self.openai.generate(prompt=f"{system}\n\n{user}", temperature=0.2)
        except Exception as e:
            logger.error(f"Block C failed: {e}")
            return {"detected_seniority": "unknown", "user_seniority": "unknown",
                    "mismatch": None, "positioning_strategy": "Unable to analyze"}

    async def evaluate_block_d(self, jd_text: str, company: str) -> Dict[str, Any]:
        """Block D: Compensation Intel — uses web search for market data."""
        system, user = prompts.block_d_prompt(jd_text, company)
        try:
            return await self.openai.generate_with_web_search(prompt=f"{system}\n\n{user}")
        except Exception as e:
            logger.error(f"Block D failed: {e}")
            return {"salary_range": None, "sources": []}

    async def evaluate_block_e(
        self, jd_text: str, resume_text: str, archetype: str, missing_keywords: list
    ) -> Dict[str, Any]:
        """Block E: Resume Personalization Plan."""
        system, user = prompts.block_e_prompt(jd_text, resume_text, archetype, missing_keywords)
        try:
            return await self.openai.generate(prompt=f"{system}\n\n{user}", temperature=0.3)
        except Exception as e:
            logger.error(f"Block E failed: {e}")
            return {"top_resume_changes": [], "keyword_injection": []}

    async def evaluate_block_f(self, jd_text: str, resume_text: str, archetype: str) -> Dict[str, Any]:
        """Block F: Interview Prep — STAR+R stories."""
        system, user = prompts.block_f_prompt(jd_text, resume_text, archetype)
        try:
            return await self.openai.generate(prompt=f"{system}\n\n{user}", temperature=0.4)
        except Exception as e:
            logger.error(f"Block F failed: {e}")
            return {"stories": []}

    async def evaluate_block_g(self, jd_text: str, job_url: Optional[str] = None) -> Dict[str, Any]:
        """Block G: Posting Legitimacy."""
        system, user = prompts.block_g_prompt(jd_text, job_url)
        try:
            return await self.openai.generate(
                prompt=f"{system}\n\n{user}",
                response_schema={
                    "type": "object",
                    "properties": {
                        "tier": {"type": "string"},
                        "signals": {"type": "array", "items": {"type": "object"}},
                        "confidence_score": {"type": "number"},
                        "recommendation": {"type": "string"},
                    },
                    "required": ["tier", "confidence_score", "recommendation"],
                },
                temperature=0.1,
            )
        except Exception as e:
            logger.error(f"Block G failed: {e}")
            return {"tier": "PROCEED_WITH_CAUTION", "confidence_score": 0.5,
                    "signals": [], "recommendation": "Unable to assess — proceed with caution"}

    def compute_overall_score(self, blocks: Dict[str, Any], ats_score: int) -> float:
        """Compute 1-5 overall score from evaluation blocks and ATS score."""
        score = 2.5

        fit = blocks.get("block_b", {}).get("overall_fit", "moderate")
        if fit == "strong":
            score += 1.0
        elif fit == "weak":
            score -= 1.0

        mismatch = blocks.get("block_c", {}).get("mismatch")
        if mismatch == "aligned":
            score += 0.5
        elif mismatch in ("overqualified", "underqualified"):
            score -= 0.3

        tier = blocks.get("block_g", {}).get("tier", "PROCEED_WITH_CAUTION")
        if tier == "HIGH_CONFIDENCE":
            score += 0.3
        elif tier == "SUSPICIOUS":
            score -= 0.5

        score += (ats_score / 100.0) * 0.7

        return max(1.0, min(5.0, round(score, 1)))

    async def run_full_evaluation(
        self,
        jd_text: str,
        resume_text: str,
        job_url: Optional[str] = None,
        company: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run all 7 evaluation blocks and return the complete result."""
        block_a = await self.evaluate_block_a(jd_text)
        archetype = block_a.get("archetype", "PLATFORM_INFRA")
        detected_company = company or "Unknown Company"

        block_b = await self.evaluate_block_b(jd_text, resume_text, archetype)
        block_c = await self.evaluate_block_c(jd_text, resume_text, archetype)
        block_d = await self.evaluate_block_d(jd_text, detected_company)

        missing_keywords = [
            m.get("requirement", "")
            for m in block_b.get("matches", [])
            if m.get("match_strength") == "gap"
        ]
        block_e = await self.evaluate_block_e(jd_text, resume_text, archetype, missing_keywords)
        block_f = await self.evaluate_block_f(jd_text, resume_text, archetype)
        block_g = await self.evaluate_block_g(jd_text, job_url)

        ats_score = 0
        try:
            from app.services.ats_scorer import DeterministicATSScorer
            scorer = DeterministicATSScorer()
            ats_result = scorer.score_resume(resume_text, jd_text)
            ats_score = ats_result.ats_score if hasattr(ats_result, "ats_score") else 0
        except Exception as e:
            logger.warning(f"ATS scorer failed, defaulting to 0: {e}")

        blocks = {
            "block_a": block_a, "block_b": block_b, "block_c": block_c,
            "block_d": block_d, "block_e": block_e, "block_f": block_f,
            "block_g": block_g,
        }
        overall_score = self.compute_overall_score(blocks, ats_score)

        return {
            "overall_score": overall_score,
            "ats_score": ats_score,
            "archetype": archetype,
            **blocks,
        }
