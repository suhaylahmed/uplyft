"""
Resume rating service - ATS is deterministic, Content and Skills use LLM for semantic understanding (no artificial floors)
"""

import re
import hashlib
from typing import Dict, Any, List, Optional
import copy

from app.services.ats_scorer import DeterministicATSScorer, ScoringResult
from app.services.ats_scorer import INDUSTRY_KEYWORDS, infer_industry_bucket, get_keyword_key_for_role
from app.services.openai_client import OpenAIClient
from app.services.prompt_builder import PromptBuilder
from app.services.market_data_service import market_data_service
from app.utils.text_cleaner import TextCleaner
from app.schemas.models import (
    ResumeRatingResult,
    KeywordsAnalysis,
    KeywordDetail,
    MissingKeywordDetail,
    SectionScores,
    CategoryRating,
    PenaltyItem,
    DetectedIssues,
    StrengthDetail,
    WeaknessDetail,
    SuggestionDetail,
    GrammarErrorDetail,
    MarketTrends,
    AIImpactAnalysis,
    ProjectDetail,
    ProjectsEvaluation,
)

# Maps user-selected industry names (from frontend) to INDUSTRY_KEYWORDS bucket keys
USER_INDUSTRY_TO_BUCKET = {
    # New industry IDs (from frontend config)
    "technology": "software",
    "finance": "finance",
    "healthcare": "healthcare",
    "education": "education",
    "ecommerce_retail": "marketing",
    "consulting": "operations",
    "manufacturing": "engineering",
    "media_creative": "marketing",
    "startups": "software",
    "government_ngo": "operations",
    "general": "",  # base role keywords only
    # Legacy display-name entries (backward compatible)
    "e-commerce": "marketing",
    "media": "marketing",
    "energy": "engineering",
    "automotive": "engineering",
    "legal": "legal",
    "sales": "sales",
    "hr": "hr",
}


class RatingService:
    """Hybrid resume rating: ATS deterministic, Content+Skills via LLM (temperature=0, rubric-based)"""

    # In-memory cache: sha256(resume_text)[:16] + ":" + score_type → int score
    # Prevents non-determinism by returning the same LLM score for identical resume text
    _score_cache: Dict[str, int] = {}

    def __init__(self):
        self.scorer = DeterministicATSScorer()
        self.openai_client = OpenAIClient()

    async def analyze(
        self, resume_text: str, job_description: str = "", role_hint: str = "",
        target_industry: str = "", target_experience: str = "",
    ) -> ResumeRatingResult:
        """
        Analyze resume using deterministic algorithms - optimized for speed.

        Args:
            resume_text: Cleaned resume content
            job_description: Optional job description for keyword matching

        Returns:
            ResumeRatingResult with comprehensive analysis

        Raises:
            ValueError: If analysis fails
        """
        try:
            # Run deterministic scoring first (fast - ~100ms)
            scoring_result = self.scorer.score_resume(resume_text, job_description)

            # Extract job role from resume (prefer provided role hint when valid)
            hinted_role = self._normalize_role_hint(role_hint)
            if hinted_role and not self._is_role_hint_consistent(
                hinted_role, resume_text, scoring_result
            ):
                hinted_role = ""
            job_role = hinted_role or self._extract_job_role(resume_text, scoring_result)
            role_confidence = self._estimate_role_confidence(resume_text, job_role)

            # Run market data and AI feedback in PARALLEL with timeouts
            import asyncio

            async def fetch_market_with_timeout():
                try:
                    return await asyncio.wait_for(
                        market_data_service.fetch_market_data(job_role), timeout=110.0
                    )
                except asyncio.TimeoutError:
                    print("Market data fetch timed out after 110s, using fallback")
                    cached = market_data_service.get_cached_market_data_for_role(job_role)
                    if cached:
                        cached_payload = dict(cached)
                        freshness = str(cached_payload.get("data_freshness") or "").strip()
                        cached_payload["source"] = "cache"
                        cached_payload["data_freshness"] = (
                            f"{freshness} | Latest live fetch timed out (70s), showing last verified market snapshot."
                        ).strip(" |")
                        return cached_payload
                    return {
                        "role": job_role,
                        "role_confidence": role_confidence,
                        "current_state": {},
                        "future_outlook": {},
                        "demand_projection": {},
                        "pivot_recommendations": [],
                        "certifications": [],
                        "sources": [],
                        "data_freshness": "Market data request timed out (110s). Check internet connectivity and API responsiveness.",
                    }
                except Exception as e:
                    print(f"Market data fetch failed: {e}")
                    cached = market_data_service.get_cached_market_data_for_role(job_role)
                    if cached:
                        cached_payload = dict(cached)
                        freshness = str(cached_payload.get("data_freshness") or "").strip()
                        cached_payload["source"] = "cache"
                        cached_payload["data_freshness"] = (
                            f"{freshness} | Latest live fetch failed, showing last verified market snapshot."
                        ).strip(" |")
                        return cached_payload
                    return {
                        "role": job_role,
                        "role_confidence": role_confidence,
                        "current_state": {},
                        "future_outlook": {},
                        "demand_projection": {},
                        "pivot_recommendations": [],
                        "certifications": [],
                        "sources": [],
                        "data_freshness": f"Market data request failed: {e}",
                    }

            # Build user context dict for prompt enrichment
            _user_context = {
                "target_role": job_role,
                "industry": target_industry or "",
                "experience": target_experience or "",
            }

            async def fetch_ai_with_timeout():
                try:
                    return await asyncio.wait_for(
                        self._get_ai_feedback(
                            resume_text, scoring_result, job_description,
                            user_context=_user_context,
                        ),
                        timeout=30.0,
                    )
                except asyncio.TimeoutError:
                    print("AI feedback timed out after 30s, using fallback")
                    return self._get_fallback_feedback(job_role)
                except Exception as e:
                    print(f"AI Feedback failed: {e}")
                    return self._get_fallback_feedback(job_role)

            # Run both operations concurrently
            market_data, qualitative_feedback = await asyncio.gather(
                fetch_market_with_timeout(),
                fetch_ai_with_timeout(),
                return_exceptions=True,
            )

            # Handle exceptions
            if isinstance(market_data, Exception):
                print(f"Market data exception: {market_data}")
                market_data = {}
            if isinstance(qualitative_feedback, Exception):
                print(f"AI feedback exception: {qualitative_feedback}")
                qualitative_feedback = self._get_fallback_feedback(job_role)

            if not isinstance(market_data, dict):
                market_data = {}
            market_data.setdefault("role", job_role)
            market_confidence = self._extract_numeric_percentage(
                market_data.get("role_confidence", 0)
            )
            if market_confidence <= 0:
                market_data["role_confidence"] = role_confidence

            # Merge AI feedback with real market data
            enhanced_feedback = self._merge_with_market_data(
                qualitative_feedback, market_data
            )

            # Convert to response format
            result = await self._build_result(
                scoring_result, enhanced_feedback, resume_text, job_role,
                user_context=_user_context,
            )

            return result

        except Exception as e:
            raise ValueError(f"Analysis failed: {str(e)}")

    async def _get_ai_feedback(
        self, resume_text: str, scoring: ScoringResult, job_description: str,
        user_context: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """Get qualitative feedback from Gemini-backed LLM client."""
        prompt = PromptBuilder.build_qualitative_feedback_prompt(
            resume_text=resume_text,
            ats_score=scoring.ats_score,
            keyword_score=scoring.keyword_score,
            missing_keywords=scoring.missing_keywords,
            job_description=job_description,
            user_context=user_context,
        )

        from app.services.openai_client import OpenAIClient
        mini_client = OpenAIClient(model="gpt-4o")
        return await mini_client.generate(prompt)

    async def _build_result(
        self,
        scoring: ScoringResult,
        feedback: Dict[str, Any],
        resume_text: str,
        inferred_role: str,
        user_context: Dict[str, Any] = None,
    ) -> ResumeRatingResult:
        """Build the ResumeRatingResult from scoring results."""
        import asyncio

        # Build strengths from AI feedback
        strengths = self._parse_strengths(feedback.get("strengths", []))

        # Build weaknesses from AI feedback
        weaknesses = self._parse_weaknesses(feedback.get("weaknesses", []))

        # Build suggestions from AI feedback
        suggestions = self._parse_suggestions(feedback.get("suggestions", []))

        # Build market trends from AI feedback
        market_trends = self._parse_market_trends(feedback.get("market_trends", {}))
        market_trends = self._sanitize_market_trends_for_role(
            market_trends=market_trends,
            inferred_role=inferred_role,
            resume_text=resume_text,
        )
        market_trends.experience_level = self._extract_experience_level(
            resume_text, inferred_role
        )

        # Build keyword analysis (all present + role-target missing keywords)
        target_industry = (user_context or {}).get("industry", "")
        keywords_analysis = self._build_keywords_analysis(
            scoring=scoring,
            resume_text=resume_text,
            market_trends=market_trends,
            inferred_role=inferred_role,
            target_industry=target_industry,
        )
        grammar_errors = self._detect_grammar_errors(resume_text)

        # ATS: deterministic keyword benchmark matching (fast, no LLM)
        # Falls back to LLM-based evaluation when role not in keyword database
        ats_score = await self._compute_ats_compatibility_score(
            resume_text=resume_text,
            keywords_analysis=keywords_analysis,
            inferred_role=inferred_role,
            user_context=user_context,
        )

        # Content + Skills: LLM rubric scoring for semantic understanding
        # Uses deterministic heuristic as fallback only if LLM fails
        content_result, skills_score = await asyncio.gather(
            self._compute_llm_content_score(
                resume_text=resume_text,
                inferred_role=inferred_role,
                grammar_errors=grammar_errors,
                user_context=user_context,
            ),
            self._compute_llm_skills_score(
                resume_text=resume_text,
                inferred_role=inferred_role,
                keywords_analysis=keywords_analysis,
                user_context=user_context,
            ),
        )

        # Destructure content result (dict with 'score' + optional detail fields)
        content_score = content_result.get("score", 50) if isinstance(content_result, dict) else content_result
        content_detail = content_result if isinstance(content_result, dict) else {}

        # Projects evaluation
        projects_list = self._extract_projects_from_resume(resume_text)
        projects_evaluation = await self._evaluate_projects_with_llm(
            projects_list, resume_text
        )

        # Factor projects into content score
        # If no projects: deduct 10 points from content score
        # If projects exist: blend projects_score into content_score (15% weight)
        if not projects_evaluation.has_projects or not projects_evaluation.projects:
            content_score = max(0, content_score - 10)
        else:
            projects_component = int(projects_evaluation.projects_score * 0.15)
            original_component = int(content_score * 0.85)
            content_score = min(100, max(0, original_component + projects_component))

        # Add project-missing skills to keywords_analysis
        for proj in projects_evaluation.projects:
            for skill in proj.missing_skills:
                existing = {m.keyword.lower() for m in keywords_analysis.missing}
                formatted = self._format_keyword_display(skill)
                if formatted and formatted.lower() not in existing:
                    keywords_analysis.missing.append(
                        MissingKeywordDetail(
                            keyword=formatted,
                            priority="Medium",
                            frequency=f"Required by project: {proj.name[:50]}",
                        )
                    )

        # Calculate overall score (weighted average — no additional gates)
        overall_score = int(
            ats_score * 0.40
            + content_score * 0.30
            + skills_score * 0.30
        )

        # Determine grade
        grade = self._get_grade(overall_score)

        # Determine verdict
        verdict = self._get_verdict(overall_score)

        deterministic_strengths = self._build_deterministic_strengths(
            resume_text=resume_text,
            scoring=scoring,
            keywords_analysis=keywords_analysis,
            ats_score=ats_score,
            content_score=content_score,
            skills_score=skills_score,
        )
        deterministic_weaknesses = self._build_deterministic_weaknesses(
            resume_text=resume_text,
            scoring=scoring,
            keywords_analysis=keywords_analysis,
            grammar_errors=grammar_errors,
            ats_score=ats_score,
            content_score=content_score,
            skills_score=skills_score,
        )
        deterministic_suggestions = self._build_deterministic_suggestions(
            resume_text=resume_text,
            scoring=scoring,
            keywords_analysis=keywords_analysis,
            grammar_errors=grammar_errors,
            inferred_role=inferred_role,
            ats_score=ats_score,
            content_score=content_score,
            skills_score=skills_score,
        )

        strengths = self._merge_strengths(strengths, deterministic_strengths, target=4)
        weaknesses = self._merge_weaknesses(weaknesses, deterministic_weaknesses, target=5)
        suggestions = self._merge_suggestions(suggestions, deterministic_suggestions, target=5)

        if not strengths:
            strengths = deterministic_strengths
        if not weaknesses:
            weaknesses = deterministic_weaknesses
        if not suggestions:
            suggestions = deterministic_suggestions

        return ResumeRatingResult(
            overall_score=overall_score,
            grade=grade,
            verdict=verdict,
            ats_score=ats_score,
            content_score=content_score,
            skills_score=skills_score,
            strengths=strengths,
            weaknesses=weaknesses,
            suggestions=suggestions,
            grammar_errors=grammar_errors,
            market_trends=market_trends,
            keywords_analysis=keywords_analysis,
            projects_evaluation=projects_evaluation,
            interview_readiness=content_detail.get("interview_readiness"),
            interview_readiness_reason=content_detail.get("interview_readiness_reason"),
            content_criteria=content_detail.get("criteria"),
            content_overall_feedback=content_detail.get("overall_feedback"),
            content_top_priorities=content_detail.get("top_3_priorities"),
            evaluation_context=content_detail.get("evaluation_context"),
        )

    def _get_ats_fixes(self, scoring: ScoringResult) -> List[str]:
        """Get top ATS fixes."""
        fixes = []
        notes = scoring.notes.get("improvements", [])

        if scoring.ats_score < 70:
            fixes.append(
                "Ensure contact information is complete and properly formatted"
            )
        if scoring.section_scores.get("skills", 0) < 50:
            fixes.append("Add or expand skills section")
        if not scoring.notes.get("section_feedback", {}).get("summary"):
            fixes.append("Add professional summary section")

        return fixes[:3]

    def _get_content_fixes(self, scoring: ScoringResult) -> List[str]:
        """Get top content fixes."""
        fixes = []

        if scoring.section_scores.get("experience", 0) < 50:
            fixes.append("Enhance experience descriptions with quantified achievements")

        if scoring.keyword_score < 50:
            fixes.append("Add more relevant skills and keywords")

        return fixes[:3]


    def _get_keyword_fixes(self, scoring: ScoringResult) -> List[str]:
        """Get top keyword fixes."""
        fixes = []

        missing = scoring.missing_keywords[:5]
        if missing:
            fixes.append(f"Add keywords: {', '.join(missing)}")

        return fixes[:3]

    def _parse_strengths(self, data: List[Dict]) -> List[StrengthDetail]:
        """Parse strengths from AI response."""
        parsed: List[StrengthDetail] = []
        for item in data or []:
            if isinstance(item, dict):
                point = self._clean_text(item.get("point", ""))
                evidence = self._clean_text(item.get("evidence", ""))
                impact = self._clean_text(item.get("impact", ""))
                if not self._is_meaningful_point(point):
                    continue
                parsed.append(
                    StrengthDetail(
                        point=point,
                        evidence=evidence,
                        impact=impact,
                    )
                )
            elif isinstance(item, str):
                point = self._clean_text(item)
                if not self._is_meaningful_point(point):
                    continue
                parsed.append(StrengthDetail(point=point))
        return parsed

    def _parse_weaknesses(self, data: List[Dict]) -> List[WeaknessDetail]:
        """Parse weaknesses from AI response."""
        parsed: List[WeaknessDetail] = []
        for item in data or []:
            if isinstance(item, dict):
                point = self._clean_text(item.get("point", ""))
                evidence = self._clean_text(item.get("evidence", ""))
                severity = self._clean_text(item.get("severity", "Major")) or "Major"
                impact = self._clean_text(item.get("impact", ""))
                if not self._is_meaningful_point(point):
                    continue
                parsed.append(
                    WeaknessDetail(
                        point=point,
                        evidence=evidence,
                        severity=severity,
                        impact=impact,
                    )
                )
            elif isinstance(item, str):
                point = self._clean_text(item)
                if not self._is_meaningful_point(point):
                    continue
                parsed.append(WeaknessDetail(point=point, severity="Major"))
        return parsed

    def _parse_suggestions(self, data: List[Dict]) -> List[SuggestionDetail]:
        """Parse suggestions from AI response."""
        parsed: List[SuggestionDetail] = []
        for item in data or []:
            if isinstance(item, dict):
                action = self._clean_text(item.get("action", ""))
                if not self._is_meaningful_action(action):
                    continue
                parsed.append(
                    SuggestionDetail(
                        priority=self._clean_text(item.get("priority", "Medium")) or "Medium",
                        action=action,
                        location=self._clean_text(item.get("location", "General")) or "General",
                        implementation_brief=self._clean_text(item.get("implementation_brief", "")),
                        expected_impact=self._clean_text(item.get("expected_impact", "")),
                    )
                )
            elif isinstance(item, str):
                action = self._clean_text(item)
                if not self._is_meaningful_action(action):
                    continue
                parsed.append(SuggestionDetail(action=action, priority="Medium"))
        return parsed

    def _clean_text(self, value: Any) -> str:
        # Strip markdown first, then normalize whitespace
        text = TextCleaner.strip_markdown(str(value or ""))
        text = re.sub(r"\s+", " ", text).strip()
        if text.lower() in {"n/a", "na", "none", "null", "unknown", "-"}:
            return ""
        return text

    def _is_meaningful_point(self, value: str) -> bool:
        text = self._clean_text(value).lower()
        if not text or len(text) < 6:
            return False
        generic = {"strength", "weakness", "improvement", "good", "bad", "n/a"}
        return text not in generic

    def _is_meaningful_action(self, value: str) -> bool:
        text = self._clean_text(value).lower()
        if not text or len(text) < 8:
            return False
        generic = {"improvement", "improve resume", "enhance resume", "suggestion", "n/a"}
        return text not in generic

    def _merge_strengths(
        self,
        ai_strengths: List[StrengthDetail],
        deterministic_strengths: List[StrengthDetail],
        target: int = 4,
    ) -> List[StrengthDetail]:
        merged: List[StrengthDetail] = []
        seen = set()
        for item in (ai_strengths or []) + (deterministic_strengths or []):
            key = self._clean_text(getattr(item, "point", "")).lower()
            if not key or key in seen:
                continue
            seen.add(key)
            merged.append(item)
            if len(merged) >= target:
                break
        return merged

    def _merge_weaknesses(
        self,
        ai_weaknesses: List[WeaknessDetail],
        deterministic_weaknesses: List[WeaknessDetail],
        target: int = 5,
    ) -> List[WeaknessDetail]:
        merged: List[WeaknessDetail] = []
        seen = set()
        for item in (ai_weaknesses or []) + (deterministic_weaknesses or []):
            key = self._clean_text(getattr(item, "point", "")).lower()
            if not key or key in seen:
                continue
            seen.add(key)
            merged.append(item)
            if len(merged) >= target:
                break
        return merged

    def _merge_suggestions(
        self,
        ai_suggestions: List[SuggestionDetail],
        deterministic_suggestions: List[SuggestionDetail],
        target: int = 5,
    ) -> List[SuggestionDetail]:
        merged: List[SuggestionDetail] = []
        seen = set()
        for item in ai_suggestions or []:
            action = self._clean_text(getattr(item, "action", ""))
            if not action:
                continue
            if len(self._clean_text(getattr(item, "implementation_brief", ""))) < 35:
                continue
            key = action.lower()
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)
            if len(merged) >= target:
                return merged

        for item in deterministic_suggestions or []:
            action = self._clean_text(getattr(item, "action", ""))
            if not action:
                continue
            key = action.lower()
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)
            if len(merged) >= target:
                break
        return merged

    def _build_deterministic_strengths(
        self,
        resume_text: str,
        scoring: ScoringResult,
        keywords_analysis: KeywordsAnalysis,
        ats_score: int,
        content_score: int,
        skills_score: int,
    ) -> List[StrengthDetail]:
        """Build evidence-based strengths when model output is unavailable."""
        strengths: List[StrengthDetail] = []
        if ats_score >= 70:
            strengths.append(
                StrengthDetail(
                    point="ATS structure is generally parseable",
                    evidence="Core sections detected and keyword extraction succeeded.",
                    impact="Improves the chance your resume is correctly indexed by ATS systems.",
                )
            )

        bullet_count = len(
            re.findall(r"^\s*(?:[-*•]|[\u2022])\s+\S+", resume_text or "", re.MULTILINE)
        )
        if content_score >= 65 and bullet_count >= 6:
            strengths.append(
                StrengthDetail(
                    point="Experience bullets are present and readable",
                    evidence=f"{bullet_count} bullet lines were detected in parsed text.",
                    impact="Makes your work history easier for recruiters to scan quickly.",
                )
            )

        present_keywords = [item.keyword for item in (keywords_analysis.present or []) if item.keyword][:8]
        if skills_score >= 60 and present_keywords:
            strengths.append(
                StrengthDetail(
                    point="Relevant skills are explicitly present",
                    evidence=", ".join(present_keywords[:5]),
                    impact="Improves semantic matching for role-specific keyword screens.",
                )
            )


        if not strengths:
            strengths.append(
                StrengthDetail(
                    point="Resume text was parsed successfully",
                    evidence="The file could be processed and scored across ATS/content/skills dimensions.",
                    impact="You can now iterate on targeted fixes using concrete scoring feedback.",
                )
            )
        return strengths[:4]

    def _build_deterministic_weaknesses(
        self,
        resume_text: str,
        scoring: ScoringResult,
        keywords_analysis: KeywordsAnalysis,
        grammar_errors: List[GrammarErrorDetail],
        ats_score: int,
        content_score: int,
        skills_score: int,
    ) -> List[WeaknessDetail]:
        """Build evidence-based weaknesses when model output is unavailable."""
        weaknesses: List[WeaknessDetail] = []

        missing_keywords = [item.keyword for item in (keywords_analysis.missing or []) if item.keyword]
        if ats_score < 70:
            weaknesses.append(
                WeaknessDetail(
                    point="ATS compatibility is below competitive threshold",
                    evidence=f"{len(missing_keywords)} role-target keywords are currently missing.",
                    severity="Major",
                    impact="Your resume is more likely to be filtered out before recruiter review.",
                )
            )

        bullets = re.findall(r"^\s*(?:[-*•]|[\u2022])\s+\S+", resume_text or "", re.MULTILINE)
        if content_score < 70:
            weaknesses.append(
                WeaknessDetail(
                    point="Experience content is not competitive enough yet",
                    evidence=f"{len(bullets)} measurable bullet lines detected.",
                    severity="Major",
                    impact="Weak achievement density lowers interview conversion.",
                )
            )

        merged_words = len(re.findall(r"\b[a-zA-Z]{19,}\b", resume_text or ""))
        if merged_words > 0:
            weaknesses.append(
                WeaknessDetail(
                    point="Parse noise reduces readability",
                    evidence=f"{merged_words} merged-word/OCR-like fragments detected.",
                    severity="Major",
                    impact="Recruiters and ATS parsers can miss key context or keywords.",
                )
            )

        if skills_score < 70 and missing_keywords:
            weaknesses.append(
                WeaknessDetail(
                    point="Skill coverage is incomplete for target market demand",
                    evidence=", ".join(missing_keywords[:5]),
                    severity="Major",
                    impact="Lower role fit compared with candidates matching more critical skills.",
                )
            )

        major_grammar = [
            issue for issue in (grammar_errors or []) if str(issue.severity or "").lower() in {"major", "critical"}
        ]
        if major_grammar:
            weaknesses.append(
                WeaknessDetail(
                    point="Writing quality issues are visible in parsed resume text",
                    evidence=major_grammar[0].snippet,
                    severity="Major",
                    impact="Undermines professional credibility and clarity during screening.",
                )
            )

        return weaknesses[:5]

    def _build_deterministic_suggestions(
        self,
        resume_text: str,
        scoring: ScoringResult,
        keywords_analysis: KeywordsAnalysis,
        grammar_errors: List[GrammarErrorDetail],
        inferred_role: str,
        ats_score: int,
        content_score: int,
        skills_score: int,
    ) -> List[SuggestionDetail]:
        """Build detailed non-generic suggestions from deterministic evidence."""
        suggestions: List[SuggestionDetail] = []
        missing_keywords = [item.keyword for item in (keywords_analysis.missing or []) if item.keyword][:8]

        if missing_keywords and (ats_score < 75 or skills_score < 75):
            suggestions.append(
                SuggestionDetail(
                    priority="Critical",
                    action="Close high-impact keyword gaps for your target role",
                    location="Summary + Skills + top 3 experience bullets",
                    implementation_brief=(
                        f"Add these missing terms only where you have real evidence: {', '.join(missing_keywords[:6])}. "
                        "Place 2-3 of them in your summary, list the rest in Skills, and weave the most important ones into achievement bullets with outcomes. "
                        "Do not keyword-stuff; each added keyword should be tied to a concrete project, metric, or deliverable."
                    ),
                    expected_impact="+8 to +16 points",
                )
            )

        bullet_count = len(
            re.findall(r"^\s*(?:[-*•]|[\u2022])\s+\S+", resume_text or "", re.MULTILINE)
        )
        if content_score < 75:
            suggestions.append(
                SuggestionDetail(
                    priority="High",
                    action="Rewrite experience bullets with outcome-first structure",
                    location="Experience section",
                    implementation_brief=(
                        f"You currently have {bullet_count} parsed bullets. For each role, rewrite bullets as: action + scope + measurable result. "
                        "Use numbers (%, revenue, cost, speed, conversion, output, team size) in at least half of bullets. "
                        "Replace weak phrasing such as 'worked on' or 'responsible for' with accountable verbs like 'led', 'designed', 'delivered', or 'improved'."
                    ),
                    expected_impact="+7 to +14 points",
                )
            )


        major_grammar = [
            issue for issue in (grammar_errors or []) if str(issue.severity or "").lower() in {"major", "critical"}
        ]
        if major_grammar:
            suggestions.append(
                SuggestionDetail(
                    priority="Medium",
                    action="Resolve major writing errors that weaken professionalism",
                    location="Detected lines with OCR/spacing and punctuation issues",
                    implementation_brief=(
                        "Fix merged words, punctuation spacing, and inconsistent text breaks before final submission. "
                        "After correction, ensure each bullet is one clear statement with one achievement. "
                        "Use the Enhance Resume flow for line-by-line cleanup, then re-score."
                    ),
                    expected_impact="+3 to +8 points",
                )
            )

        if not suggestions:
            suggestions.append(
                SuggestionDetail(
                    priority="Medium",
                    action="Increase role evidence density",
                    location="Summary and Experience",
                    implementation_brief=(
                        f"Tailor the opening summary to '{inferred_role or 'your target role'}' and ensure every listed skill appears in at least one experience bullet. "
                        "Focus on concrete outcomes and domain-specific tools to improve ranking quality."
                    ),
                    expected_impact="+4 to +9 points",
                )
            )

        return suggestions[:5]

    def _detect_grammar_errors(self, resume_text: str) -> List[GrammarErrorDetail]:
        """Detect grammar/writing issues using deterministic heuristics."""
        if not resume_text:
            return []

        errors: List[GrammarErrorDetail] = []
        seen = set()
        lines = [line.strip() for line in resume_text.splitlines() if line.strip()]

        def add_error(issue_type: str, snippet: str, suggestion: str, severity: str) -> None:
            key = (issue_type, snippet.strip().lower())
            if key in seen:
                return
            seen.add(key)
            errors.append(
                GrammarErrorDetail(
                    issue_type=issue_type,
                    snippet=snippet[:180],
                    suggestion=suggestion,
                    severity=severity,
                )
            )

        merged_word_pattern = re.compile(r"\b[a-zA-Z]{19,}\b")
        spacing_after_punct_pattern = re.compile(r"([,;:])([A-Za-z])")
        repeated_punct_pattern = re.compile(r"[,\.;:!?]{2,}")
        double_space_pattern = re.compile(r"\S {2,}\S")

        for line in lines:
            merged_match = merged_word_pattern.search(line)
            if merged_match:
                token = merged_match.group(0)
                if token.isalpha():
                    add_error(
                        "Spacing / OCR merge",
                        token,
                        "This appears to be merged words. Split into separate words (e.g., 'mentoring and coaching').",
                        "Major",
                    )

            punct_match = spacing_after_punct_pattern.search(line)
            if punct_match:
                snippet = line[max(0, punct_match.start() - 20) : punct_match.end() + 20]
                add_error(
                    "Punctuation spacing",
                    snippet,
                    "Add a space after punctuation marks.",
                    "Minor",
                )

            rep_match = repeated_punct_pattern.search(line)
            if rep_match:
                add_error(
                    "Repeated punctuation",
                    rep_match.group(0),
                    "Use a single punctuation mark unless stylistically required.",
                    "Minor",
                )

            if double_space_pattern.search(line):
                add_error(
                    "Inconsistent spacing",
                    line,
                    "Normalize extra spaces for cleaner readability.",
                    "Minor",
                )

        return errors[:20]

    def _parse_market_trends(self, data: Dict) -> MarketTrends:
        """Parse market trends from AI response."""
        if not data:
            print("WARNING: No market trends data provided")
            return MarketTrends()

        current_state = data.get("current_state", {})
        future_outlook = market_data_service._normalize_future_outlook(data)
        pivot_recommendations = market_data_service._normalize_pivot_recommendations(data)
        certifications = data.get("certifications", [])
        inferred_role = data.get("role") or data.get("inferred_role", "")
        role_confidence = self._extract_numeric_percentage(data.get("role_confidence", 0))
        sources = self._normalize_sources(data.get("sources", []))
        projection_payload = (
            data.get("demand_projection")
            or data.get("job_demand_projection")
            or data.get("demand_trend")
            or data.get("future_outlook", {}).get("demand_projection", {})
            or {}
        )
        demand_projection = market_data_service._normalize_demand_projection(
            projection_payload
        )

        print(
            f"DEBUG: Parsing market trends, future_outlook keys: {future_outlook.keys() if future_outlook else 'None'}"
        )

        def strip_markdown_list(items: list) -> list:
            if not isinstance(items, list):
                return []
            return [TextCleaner.strip_markdown(str(x)) for x in items]

        def get_ai_adaptation_strategy(future_outlook) -> Any:
            if not future_outlook:
                return []
            strat = future_outlook.get("ai_adaptation_strategy", [])
            if isinstance(strat, list):
                return strat
            return TextCleaner.strip_markdown(str(strat))

        # Parse AI impact analysis from future_outlook
        ai_impact = AIImpactAnalysis(
            ai_job_takeover_risk=TextCleaner.strip_markdown(
                future_outlook.get("ai_job_takeover_risk", "") if future_outlook else ""
            ),
            ai_impact_percentage=TextCleaner.strip_markdown(
                future_outlook.get("ai_impact_percentage", "") if future_outlook else ""
            ),
            ai_tools_affecting_role=future_outlook.get("ai_tools_affecting_role", [])
            if future_outlook
            else [],
            ai_resistant_skills=strip_markdown_list(
                future_outlook.get("ai_resistant_skills", []) if future_outlook else []
            ),
            timeline_to_ai_impact=TextCleaner.strip_markdown(
                future_outlook.get("timeline_to_ai_impact", "") if future_outlook else ""
            ),
            ai_adaptation_strategy=get_ai_adaptation_strategy(future_outlook),
            automation_breakdown=future_outlook.get("automation_breakdown", {})
            if future_outlook
            else {},
            ai_augmented_skills=strip_markdown_list(
                future_outlook.get("ai_augmented_skills", []) if future_outlook else []
            ),
            obsolete_skills=strip_markdown_list(
                future_outlook.get("obsolete_skills", []) if future_outlook else []
            ),
            emerging_skills=strip_markdown_list(
                future_outlook.get("emerging_skills", []) if future_outlook else []
            ),
        )

        print(
            f"DEBUG: AI impact risk: {ai_impact.ai_job_takeover_risk}, timeline: {ai_impact.timeline_to_ai_impact}"
        )

        return MarketTrends(
            inferred_role=inferred_role,
            role_confidence=role_confidence,
            current_state=current_state,
            future_outlook=future_outlook,
            ai_impact=ai_impact,
            pivot_recommendations=pivot_recommendations,
            certifications=certifications,
            demand_projection=demand_projection,
            sources=sources,
            data_freshness=data.get("data_freshness", ""),
        )

    def _build_keywords_analysis(
        self,
        scoring: ScoringResult,
        resume_text: str,
        market_trends: MarketTrends,
        inferred_role: str,
        target_industry: str = "",
    ) -> KeywordsAnalysis:
        """Build complete keyword analysis with role-target keyword gaps."""
        resume_text = resume_text or ""
        resume_lower = resume_text.lower()

        extracted_keywords = []
        try:
            extracted_keywords = self.scorer._extract_skills_from_resume(resume_text)
        except Exception:
            extracted_keywords = []
        extracted_keywords += self._extract_resume_keywords_from_text(resume_text)

        present_raw = list(scoring.matched_keywords or []) + list(extracted_keywords or [])
        present_unique = []
        seen_present = set()
        for keyword in present_raw:
            token = re.sub(r"\s+", " ", str(keyword or "")).strip()
            token_lower = token.lower()
            if (
                len(token_lower) < 2
                or token_lower in seen_present
                or not self._is_keyword_candidate(token_lower)
            ):
                continue
            seen_present.add(token_lower)
            present_unique.append(token)

        matched_set = {str(k).lower() for k in scoring.matched_keywords or []}
        keywords_present = [
            KeywordDetail(
                keyword=self._format_keyword_display(keyword),
                category=self._infer_keyword_category(keyword),
                strength=self._infer_keyword_strength(keyword, resume_lower, matched_set),
            )
            for keyword in present_unique
        ]

        # Always use deterministic benchmark so the same resume produces the
        # same missing-keywords list every time.  Market data is still returned
        # for display purposes but is NOT used for scoring.
        keyword_key = get_keyword_key_for_role(inferred_role, target_industry)
        benchmark = self._deterministic_role_keyword_benchmark(
            inferred_role=inferred_role,
            resume_text=resume_text,
            target_industry=target_industry,
        )
        missing_list: List[MissingKeywordDetail] = []
        for keyword, priority, frequency in benchmark:
            key = keyword.lower()
            # Mark as present if extracted OR found in resume text directly
            if key in seen_present or self._keyword_in_text(key, resume_lower):
                continue
            missing_list.append(
                MissingKeywordDetail(
                    keyword=self._format_keyword_display(keyword),
                    priority=priority,
                    frequency=frequency,
                )
            )

        if not missing_list:
            missing_list = [
                MissingKeywordDetail(
                    keyword=self._format_keyword_display(kw),
                    priority="High" if scoring.keyword_score < 50 else "Medium",
                    frequency="Parsed resume-vs-target keyword gap",
                )
                for kw in (scoring.missing_keywords or [])
                if self._is_role_relevant_keyword(kw, inferred_role, resume_text)
            ]

        return KeywordsAnalysis(
            present=keywords_present,
            missing=missing_list[:80],
            keyword_pool=keyword_key,
        )

    def _extract_resume_keywords_from_text(self, resume_text: str) -> List[str]:
        """Extract additional keywords from the resume skills section text."""
        if not resume_text:
            return []

        lines = [line.strip() for line in resume_text.splitlines()]
        keyword_lines: List[str] = []
        collecting = False
        section_stop = {
            "experience",
            "work experience",
            "education",
            "projects",
            "certifications",
            "summary",
            "profile",
            "about me",
            "languages",
            "selected publications",
            "publications",
            "patents",
        }

        for raw_line in lines:
            line = re.sub(r"\s+", " ", raw_line).strip()
            lower = line.lower().strip(":")
            if re.match(r"^(skills|technical skills|core competencies|toolkit)\b", lower):
                collecting = True
                # Keep inline skills that may follow the header.
                after_header = re.sub(
                    r"^(skills|technical skills|core competencies|toolkit)\s*[:\-]?\s*",
                    "",
                    line,
                    flags=re.IGNORECASE,
                )
                if after_header:
                    keyword_lines.append(after_header)
                continue

            if collecting and any(
                lower == stop
                or lower.startswith(f"{stop}:")
                or lower.startswith(f"{stop} ")
                for stop in section_stop
            ):
                collecting = False
                continue

            if collecting and line:
                keyword_lines.append(line)

        candidate_text = "\n".join(keyword_lines)
        if not candidate_text:
            return []

        stopwords = {
            "and",
            "with",
            "for",
            "the",
            "using",
            "tools",
            "skills",
            "platforms",
            "technologies",
            "applications",
        }

        raw_tokens = re.split(r"[,|;•\n/]+", candidate_text)
        extracted: List[str] = []
        for token in raw_tokens:
            cleaned = re.sub(r"[^A-Za-z0-9\+\#\-\.\s]", " ", token)
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            lower = cleaned.lower()
            if not cleaned or lower in stopwords:
                continue
            if any(
                lower.startswith(prefix)
                for prefix in ["created ", "managed ", "led ", "experience "]
            ):
                continue
            if len(cleaned) < 2 or len(cleaned) > 48:
                continue
            if len(cleaned.split()) > 4:
                continue
            if not self._looks_like_skill_token(lower):
                continue
            extracted.append(cleaned)
        return extracted

    def _extract_role_keyword_benchmark(
        self, market_trends: MarketTrends, inferred_role: str, resume_text: str
    ) -> List[tuple[str, str, str]]:
        """Build source-backed benchmark keyword set for missing-keyword detection."""
        future = market_trends.future_outlook or {}
        latest_keywords = future.get("latest_role_keywords", {})
        benchmark: List[tuple[str, str, str]] = []

        def add_keywords(
            items: Any, priority: str, frequency: str
        ) -> None:
            if isinstance(items, str):
                items_local = [x.strip() for x in items.split(",") if x.strip()]
            elif isinstance(items, list):
                items_local = items
            else:
                items_local = []
            for item in items_local:
                keyword = re.sub(r"\s+", " ", str(item or "")).strip()
                if len(keyword) < 2:
                    continue
                benchmark.append((keyword, priority, frequency))

        if isinstance(latest_keywords, dict):
            add_keywords(
                latest_keywords.get("must_have", []),
                "High",
                "In-demand must-have keyword for this role",
            )
            add_keywords(
                latest_keywords.get("emerging", []),
                "Emerging",
                "Emerging in-demand keyword for this role",
            )

        add_keywords(
            future.get("ai_augmented_skills", []),
            "High",
            "AI-augmented demand keyword",
        )
        add_keywords(
            future.get("emerging_skills", []),
            "Emerging",
            "Emerging market skill for this role",
        )
        add_keywords(
            future.get("ai_resistant_skills", []),
            "Medium",
            "Durable human-skill keyword",
        )

        deduped: List[tuple[str, str, str]] = []
        seen = set()
        for keyword, priority, frequency in benchmark:
            lower = keyword.lower()
            if lower in seen:
                continue
            seen.add(lower)
            deduped.append((keyword, priority, frequency))
        return self._filter_role_relevant_benchmark_terms(
            benchmark=deduped,
            inferred_role=inferred_role,
            resume_text=resume_text,
        )

    # ── KB keyword extraction helpers ──────────────────────────────────────

    _KB_NOISE = {
        "high", "low", "medium", "very", "strong", "entry", "level", "senior",
        "mid", "lead", "director", "months", "years", "timeline", "salary",
        "range", "growth", "potential", "match", "option", "skills", "impact",
        "credibility", "roi", "primary", "none", "new", "the", "and", "for",
        "with", "from", "into", "not", "but", "are", "was", "that", "this",
        "will", "can", "has", "being", "more", "also", "than", "most",
        "etc", "yes", "other", "both", "all", "any", "some", "many",
        "business impact matters", "portfolio quality critical",
        "visibility matters", "show end-to-end work", "hottest skill in 2026",
    }

    def _extract_kb_keywords(self, raw_text: str) -> List[str]:
        """Extract actionable skill/tool keywords from a KB market report."""
        keywords: list[str] = []
        seen: set[str] = set()

        text = re.sub(r"\n{2,}", "\n", raw_text)

        def _add(item: str):
            clean = re.sub(r"\([\d\-–]+\s*months?\)", "", item).strip()
            clean = re.sub(r"^[-•*]\s*", "", clean).strip()
            clean = re.sub(r"^\d+\.\s+", "", clean).strip().rstrip(".")
            clean_lower = clean.lower()
            if len(clean) < 3 or len(clean) > 60:
                return
            if clean_lower in seen or clean_lower in self._KB_NOISE:
                return
            if re.match(r"^[\d$%,\s\-–+]+$", clean):
                return
            # Skip rating-like entries: "Credibility: 8/10", "ROI: 3-6 months"
            if re.search(r"\d+/\d+", clean):
                return
            seen.add(clean_lower)
            keywords.append(clean)

        for pattern in [
            r"###\s*(?:AI-Resistant Skills|Emerging Skills)[^\n]*\n((?:[-•*]\s*[^\n]+\n?)+)",
            r"\*\*(?:Skills to Develop|Transferable Skills|Key Skills?)\*\*:?\s*\n((?:(?:\d+\.\s*|[-•*]\s*)[^\n]+\n?)+)",
        ]:
            for match in re.finditer(pattern, text):
                block = match.group(1)
                items = re.split(r"\n(?:[-•*]|\d+\.)\s*", block)
                for item in items:
                    if not item.strip():
                        continue
                    paren = re.search(r"\(([^)]+)\)", item)
                    if paren:
                        for tool in paren.group(1).split(","):
                            _add(tool.strip())
                        _add(re.sub(r"\s*\([^)]+\)", "", item))
                    else:
                        _add(item)

        for match in re.finditer(
            r"\*\*([A-Z][^*]{5,60}(?:Certifi(?:cate|cation)|Professional|Expert|Specialist)[^*]*)\*\*",
            text,
        ):
            _add(match.group(1))

        for match in re.finditer(r"\*\*([^*]+)\*\*\s*[-–—]\s*(?:Learn\s+)([^\n]+)", text):
            for tool in match.group(2).split(","):
                _add(tool.strip())

        return keywords

    def _deterministic_role_keyword_benchmark(
        self, inferred_role: str, resume_text: str, target_industry: str = "",
    ) -> List[tuple[str, str, str]]:
        """Role keyword benchmark sourced ONLY from the single matching
        INDUSTRY_KEYWORDS bucket for the inferred role.

        target_industry is passed to get_keyword_key_for_role() only as a
        last-resort fallback for ambiguous role strings — it never adds a
        second keyword pool.  KB keywords are NOT merged to avoid markdown
        parsing artifacts contaminating the keyword list.
        """
        import logging
        logger = logging.getLogger(__name__)

        benchmark: List[tuple[str, str, str]] = []

        # Use strict role→key mapper (single pool, no merging)
        keyword_key = get_keyword_key_for_role(inferred_role, target_industry)
        selected = INDUSTRY_KEYWORDS.get(keyword_key, INDUSTRY_KEYWORDS["default"])
        for keyword in selected.get("critical", []):
            benchmark.append((keyword, "High", "Role-critical benchmark keyword"))
        for keyword in selected.get("high", []):
            benchmark.append((keyword, "Medium", "High-frequency benchmark keyword"))
        for keyword in selected.get("emerging", []):
            benchmark.append((keyword, "Emerging", "Emerging benchmark keyword"))
        logger.info("[RATING] Static benchmark: %d keywords from bucket=%s", len(benchmark), keyword_key)

        # Deduplicate (case-insensitive)
        deduped = []
        seen = set()
        for keyword, priority, frequency in benchmark:
            key = keyword.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append((keyword, priority, frequency))
        return deduped

    def _infer_industry_bucket(self, inferred_role: str, resume_text: str) -> str:
        """Infer keyword benchmark bucket with weighted role+text evidence.

        Uses whole-word matching to prevent false positives like
        "therapist" matching "api" or "consulted" matching "sql".
        """
        role = (inferred_role or "").lower()
        text = (resume_text or "").lower()
        head = "\n".join((resume_text or "").lower().splitlines()[:80])

        def hits(signals: List[str], haystack: str) -> int:
            """Count signal matches using word-boundary regex to avoid substrings."""
            count = 0
            for token in signals:
                if not token:
                    continue
                # Use regex word-boundary for single words; exact phrase for multi-word
                escaped = re.escape(token)
                if re.search(rf"\b{escaped}\b", haystack):
                    count += 1
            return count

        buckets = {
            # ── SPECIFIC ROLE BUCKETS (checked first for precision) ──────────
            "ai_engineer": {
                "strong": ["ai engineer", "artificial intelligence engineer", "llm engineer", "generative ai engineer", "applied ai", "ai/ml engineer"],
                "support": ["langchain", "openai api", "rag", "prompt engineering", "vector database", "llm", "hugging face", "fine-tuning"],
            },
            "machine_learning_engineer": {
                "strong": ["machine learning engineer", "ml engineer", "applied scientist", "deep learning engineer"],
                "support": ["tensorflow", "pytorch", "scikit-learn", "mlops", "model deployment", "feature engineering", "model training", "hyperparameter"],
            },
            "mlops_engineer": {
                "strong": ["mlops engineer", "ml platform engineer", "ml infrastructure engineer", "ml ops"],
                "support": ["mlflow", "kubeflow", "model monitoring", "feature store", "model registry", "bentoml", "seldon"],
            },
            "data_scientist": {
                "strong": ["data scientist", "research scientist", "applied scientist", "quantitative analyst"],
                "support": ["machine learning", "statistics", "jupyter", "pandas", "numpy", "scikit-learn", "feature engineering", "hypothesis testing"],
            },
            "data_analyst": {
                "strong": ["data analyst", "analytics analyst", "business analyst", "reporting analyst", "insights analyst"],
                "support": ["sql", "tableau", "power bi", "looker", "excel", "dashboard", "kpi", "data visualization", "reporting"],
            },
            "data_engineer": {
                "strong": ["data engineer", "analytics engineer", "etl engineer", "data platform engineer"],
                "support": ["spark", "airflow", "kafka", "dbt", "etl", "data pipeline", "data warehouse", "snowflake", "databricks"],
            },
            "bi_analyst": {
                "strong": ["bi analyst", "business intelligence analyst", "bi developer", "business intelligence developer", "bi engineer"],
                "support": ["power bi", "tableau", "looker", "data warehouse", "etl", "data modeling", "dimensional modeling", "reporting"],
            },
            "software_architect": {
                "strong": ["software architect", "solution architect", "enterprise architect", "technical architect", "chief architect", "principal architect"],
                "support": ["system design", "design patterns", "microservices", "cloud architecture", "distributed systems", "api design"],
            },
            "engineering_manager": {
                "strong": ["engineering manager", "director of engineering", "vp of engineering", "head of engineering", "software engineering manager"],
                "support": ["team leadership", "technical roadmap", "okrs", "hiring", "code review", "developer productivity"],
            },
            "backend_developer": {
                "strong": ["backend developer", "backend engineer", "server-side developer", "api developer", "backend software engineer"],
                "support": ["node.js", "python", "rest api", "postgresql", "redis", "microservices", "docker", "sql"],
            },
            "frontend_developer": {
                "strong": ["frontend developer", "frontend engineer", "ui developer", "web developer", "react developer", "javascript developer"],
                "support": ["react", "typescript", "javascript", "html", "css", "tailwind", "next.js", "responsive design"],
            },
            "full_stack_developer": {
                "strong": ["full stack developer", "full stack engineer", "fullstack developer", "fullstack engineer", "full-stack developer"],
                "support": ["react", "node.js", "typescript", "postgresql", "docker", "aws", "rest api", "ci/cd"],
            },
            "devops_engineer": {
                "strong": ["devops engineer", "site reliability engineer", "sre", "platform engineer", "infrastructure engineer", "cloud engineer", "devops"],
                "support": ["kubernetes", "docker", "terraform", "ansible", "ci/cd", "monitoring", "linux", "aws"],
            },
            "devsecops": {
                "strong": ["devsecops", "devsecops engineer", "security engineer", "appsec engineer", "application security engineer"],
                "support": ["sast", "dast", "owasp", "container security", "supply chain security", "sbom", "zero-trust"],
            },
            "cybersecurity_analyst": {
                "strong": ["cybersecurity analyst", "security analyst", "information security analyst", "soc analyst", "threat analyst"],
                "support": ["siem", "incident response", "threat intelligence", "penetration testing", "vulnerability assessment", "firewalls"],
            },
            "qa_engineer": {
                "strong": ["qa engineer", "quality assurance engineer", "test engineer", "sdet", "software tester", "automation engineer", "quality engineer"],
                "support": ["selenium", "cypress", "playwright", "test automation", "api testing", "regression testing", "test planning"],
            },
            "android_developer": {
                "strong": ["android developer", "android engineer", "mobile developer", "android software engineer"],
                "support": ["kotlin", "jetpack compose", "android sdk", "mvvm", "room database", "gradle", "coroutines"],
            },
            "ios_developer": {
                "strong": ["ios developer", "ios engineer", "swift developer", "mobile developer", "apple developer"],
                "support": ["swift", "swiftui", "uikit", "xcode", "core data", "combine", "swiftui"],
            },
            "game_developer": {
                "strong": ["game developer", "game engineer", "unity developer", "unreal developer", "gameplay programmer", "game programmer"],
                "support": ["unity", "unreal engine", "c++", "c#", "shader programming", "game physics", "3d mathematics"],
            },
            "server_side_game_developer": {
                "strong": ["server side game developer", "game server engineer", "online game developer", "multiplayer game developer", "game backend engineer"],
                "support": ["game server architecture", "multiplayer networking", "udp", "tcp", "anti-cheat", "latency optimization", "aws gamelift"],
            },
            "blockchain_developer": {
                "strong": ["blockchain developer", "smart contract developer", "web3 developer", "solidity developer", "ethereum developer", "defi developer"],
                "support": ["solidity", "ethereum", "smart contracts", "web3.js", "hardhat", "defi", "nft", "token standards"],
            },
            "creative_designer": {
                "strong": ["creative designer", "ux designer", "ui designer", "ui/ux designer", "product designer", "interaction designer", "user experience designer", "graphic designer", "visual designer", "brand designer", "art director", "motion designer", "web designer"],
                "support": ["figma", "adobe xd", "sketch", "wireframe", "prototype", "user research", "design system", "usability", "photoshop", "illustrator", "indesign", "typography", "branding", "motion graphics", "after effects", "logo design", "adobe creative suite"],
            },
            "product_manager": {
                "strong": ["product manager", "product management", "product owner", "head of product", "vp of product", "senior product manager"],
                "support": ["roadmap", "go-to-market", "product strategy", "prioritization", "user stories", "product roadmap", "prd"],
            },
            "technical_writer": {
                "strong": ["technical writer", "documentation engineer", "content engineer", "developer educator", "technical documentation specialist"],
                "support": ["markdown", "api documentation", "confluence", "dita", "docs-as-code", "swagger", "openapi"],
            },
            "developer_relations": {
                "strong": ["developer relations", "developer advocate", "devrel", "developer evangelist", "community engineer", "dev rel"],
                "support": ["developer community", "sdk", "technical blogging", "open source", "conference talks", "tutorials", "developer advocacy"],
            },
            "marketing_manager": {
                "strong": ["marketing manager", "marketing director", "digital marketer", "content marketer", "growth marketer", "brand manager", "marketing specialist"],
                "support": ["seo", "sem", "content marketing", "google analytics", "paid ads", "campaign", "conversion", "email marketing"],
            },
            "sales_manager": {
                "strong": ["sales manager", "account executive", "account manager", "business development", "sales representative", "sales director", "vp of sales", "regional sales"],
                "support": ["salesforce", "crm", "lead generation", "pipeline", "quota", "cold calling", "prospecting", "revenue", "upselling"],
            },
            "consultant": {
                "strong": ["consultant", "management consultant", "strategy consultant", "business consultant", "advisory", "senior consultant", "principal consultant"],
                "support": ["business analysis", "stakeholder management", "change management", "strategy", "client management", "problem solving", "workshop"],
            },
            "accountant": {
                "strong": ["accountant", "cpa", "staff accountant", "senior accountant", "controller", "bookkeeper", "auditor"],
                "support": ["gaap", "quickbooks", "accounts payable", "accounts receivable", "tax preparation", "reconciliation", "month-end close", "auditing"],
            },
            "financial_analyst": {
                "strong": ["financial analyst", "finance analyst", "investment analyst", "equity analyst", "fp&a analyst", "fp&a manager", "chief financial officer", "cfo"],
                "support": ["financial modeling", "dcf", "valuation", "bloomberg", "cfa", "forecasting", "variance analysis", "budget analysis"],
            },
            "hr_manager": {
                "strong": ["hr manager", "human resources", "recruiter", "talent acquisition", "people operations", "hr director", "hr business partner", "recruiting manager"],
                "support": ["onboarding", "performance management", "employee relations", "hris", "workday", "compensation", "workforce planning", "applicant tracking"],
            },
            "operations_manager": {
                "strong": ["operations manager", "operations director", "chief operating officer", "coo", "vp operations", "head of operations"],
                "support": ["process improvement", "lean", "six sigma", "kpi", "erp", "supply chain", "vendor management", "logistics"],
            },
            "project_manager": {
                "strong": ["project manager", "program manager", "pmo", "scrum master", "agile coach", "delivery manager", "it project manager"],
                "support": ["pmp", "agile", "scrum", "jira", "risk management", "budget management", "resource planning", "ms project", "stakeholder communication"],
            },
            "registered_nurse": {
                "strong": ["registered nurse", "rn", "staff nurse", "charge nurse", "clinical nurse", "nurse practitioner", "advanced practice nurse"],
                "support": ["patient assessment", "ehr", "medication administration", "bls", "acls", "wound care", "iv therapy", "hipaa"],
            },
            "physician": {
                "strong": ["physician", "doctor", "medical doctor", "md", "do", "attending physician", "resident physician", "hospitalist", "surgeon"],
                "support": ["clinical diagnosis", "ehr", "patient care", "evidence-based medicine", "prescribing", "differential diagnosis", "clinical reasoning"],
            },
            "pharmacist": {
                "strong": ["pharmacist", "clinical pharmacist", "pharmacy manager", "pharmacy director", "pharm.d"],
                "support": ["drug interaction", "prescription verification", "patient counseling", "clinical pharmacy", "medication management", "hipaa", "immunizations"],
            },
            "physical_therapist": {
                "strong": ["physical therapist", "physiotherapist", "pt", "physical therapy", "sports physical therapist", "outpatient pt"],
                "support": ["manual therapy", "exercise prescription", "rehabilitation", "patient education", "treatment planning", "therapeutic exercise", "gait analysis"],
            },
            "medical_assistant": {
                "strong": ["medical assistant", "clinical medical assistant", "certified medical assistant", "cma", "rma"],
                "support": ["vital signs", "ehr documentation", "phlebotomy", "medical terminology", "hipaa", "patient intake", "clinical support"],
            },
            "teacher_educator": {
                "strong": ["teacher", "professor", "instructor", "lecturer", "educator", "curriculum developer", "education coordinator", "tutor", "training specialist"],
                "support": ["curriculum", "lesson plan", "classroom management", "lms", "google classroom", "canvas", "student assessment", "differentiated instruction", "iep"],
            },
            "lawyer": {
                "strong": ["lawyer", "attorney", "paralegal", "legal counsel", "solicitor", "barrister", "compliance officer", "legal advisor", "general counsel"],
                "support": ["litigation", "contract drafting", "legal research", "westlaw", "lexisnexis", "discovery", "due diligence", "regulatory compliance"],
            },
            # ── LEGACY BROAD BUCKETS (fallback) ──────────────────────────────
            "software": {
                "strong": ["software engineer", "backend engineer", "frontend engineer", "full stack", "fullstack", "devops engineer", "site reliability", "sre", "platform engineer"],
                "support": ["microservices", "rest api", "python", "javascript", "typescript", "react", "docker", "kubernetes", "aws", "ci/cd"],
            },
            "data": {
                "strong": ["data scientist", "data analyst", "machine learning engineer", "ml engineer", "data engineer", "analytics engineer"],
                "support": ["machine learning", "feature engineering", "model training", "statistics", "scikit-learn", "tensorflow", "pytorch", "nlp", "computer vision", "pandas", "spark", "airflow"],
            },
            "design": {
                "strong": ["ux designer", "ui designer", "ui/ux", "product designer", "interaction designer", "web designer"],
                "support": ["figma", "adobe xd", "sketch", "wireframe", "prototype", "user research", "design system", "usability"],
            },
            "product": {
                "strong": ["product manager", "product management", "product owner", "head of product", "vp of product"],
                "support": ["roadmap", "go-to-market", "product strategy", "prioritization", "user stories", "product roadmap"],
            },
            "marketing": {
                "strong": ["marketing manager", "marketing director", "digital marketer", "content marketer", "growth marketer", "brand manager", "marketing specialist"],
                "support": ["seo", "sem", "content marketing", "google analytics", "paid ads", "campaign", "conversion", "email marketing"],
            },
            "healthcare": {
                "strong": ["nurse", "registered nurse", "physician", "doctor", "surgeon", "pharmacist", "dentist", "physical therapist", "occupational therapist", "medical doctor", "healthcare professional", "clinical"],
                "support": ["patient care", "ehr", "epic", "hipaa", "medication", "triage", "clinical assessment", "bls", "acls"],
            },
            "finance": {
                "strong": ["accountant", "cpa", "financial analyst", "chief financial officer", "cfo", "controller", "auditor", "investment banker", "financial advisor", "tax advisor", "actuary", "bookkeeper"],
                "support": ["gaap", "ifrs", "financial modeling", "budgeting", "forecasting", "accounts payable", "accounts receivable", "audit", "tax", "quickbooks", "sap", "balance sheet"],
            },
            "legal": {
                "strong": ["lawyer", "attorney", "paralegal", "legal counsel", "solicitor", "barrister", "compliance officer", "legal advisor", "general counsel", "associate attorney"],
                "support": ["litigation", "contract drafting", "legal research", "westlaw", "lexisnexis", "discovery", "due diligence", "regulatory compliance", "gdpr", "legal writing"],
            },
            "sales": {
                "strong": ["sales manager", "account executive", "account manager", "business development", "sales representative", "sales director", "vp of sales", "regional sales", "sales engineer"],
                "support": ["salesforce", "crm", "lead generation", "pipeline", "quota", "cold calling", "prospecting", "revenue", "upselling", "closing"],
            },
            "hr": {
                "strong": ["hr manager", "human resources", "recruiter", "talent acquisition", "people operations", "hr director", "hr business partner", "recruiting manager", "talent manager"],
                "support": ["onboarding", "performance management", "employee relations", "hris", "workday", "compensation", "benefits", "workforce planning", "applicant tracking"],
            },
            "education": {
                "strong": ["teacher", "professor", "instructor", "lecturer", "educator", "curriculum developer", "education coordinator", "tutor", "training specialist", "learning specialist"],
                "support": ["curriculum", "lesson plan", "classroom management", "lms", "google classroom", "canvas", "student assessment", "differentiated instruction", "iep"],
            },
            "operations": {
                "strong": ["operations manager", "supply chain manager", "logistics manager", "project manager", "program manager", "operations director", "chief operating officer", "coo", "process improvement"],
                "support": ["lean", "six sigma", "kpi", "erp", "procurement", "inventory", "vendor management", "pmp", "scrum master", "workflow"],
            },
            "engineering": {
                "strong": ["civil engineer", "mechanical engineer", "electrical engineer", "structural engineer", "chemical engineer", "aerospace engineer", "industrial engineer", "manufacturing engineer"],
                "support": ["autocad", "solidworks", "matlab", "ansys", "revit", "finite element", "quality assurance", "iso", "bim"],
            },
        }

        best_bucket = "default"
        best_score = 0.0
        best_role_score = 0.0
        for bucket, config in buckets.items():
            strong = config["strong"]
            support = config["support"]
            # Role label carries the highest weight
            role_score = hits(strong, role) * 8.0 + hits(support, role) * 5.0
            score = role_score
            score += hits(strong, head) * 3.0
            score += hits(support, head) * 1.8
            score += hits(strong, text) * 1.6
            score += hits(support, text) * 1.0
            if score > best_score:
                best_score = score
                best_bucket = bucket
                best_role_score = role_score

        # If no role-level signal matched, stay "default" rather than
        # picking a bucket based on resume text keywords alone.
        if best_role_score < 1.0 and best_bucket != "default":
            best_bucket = "default"
            best_score = 0.0

        return best_bucket

    def _role_family(self, role: str) -> str:
        """Map role labels into broad families for consistency checks."""
        normalized = re.sub(r"\s+", " ", str(role or "").strip().lower())
        if not normalized:
            return "unknown"
        if any(
            token in normalized
            for token in [
                "graphic designer",
                "visual designer",
                "brand designer",
                "illustrator",
                "art director",
            ]
        ):
            return "graphic_design"
        if any(
            token in normalized
            for token in [
                "ui/ux designer",
                "ux designer",
                "ui designer",
                "product designer",
            ]
        ):
            return "ux_design"
        if any(
            token in normalized
            for token in ["data scientist", "data analyst", "machine learning", "ml engineer"]
        ):
            return "data"
        if any(
            token in normalized
            for token in ["software engineer", "software developer", "backend", "frontend", "full stack"]
        ):
            return "software"
        if any(token in normalized for token in ["devops engineer", "site reliability", "sre", "platform engineer"]):
            return "devops"
        if "product manager" in normalized or "product management" in normalized:
            return "product"
        if "marketing" in normalized:
            return "marketing"
        return "other"

    def _roles_are_compatible(self, expected_role: str, candidate_role: str) -> bool:
        """Check whether two role labels belong to the same family."""
        expected_family = self._role_family(expected_role)
        candidate_family = self._role_family(candidate_role)
        if expected_family == "unknown" or candidate_family == "unknown":
            return True
        if expected_family == candidate_family:
            return True
        design_families = {"graphic_design", "ux_design"}
        if expected_family in design_families and candidate_family in design_families:
            return True
        software_families = {"software", "devops"}
        if expected_family in software_families and candidate_family in software_families:
            return True
        return False

    def _is_role_relevant_keyword(
        self, keyword: str, inferred_role: str, resume_text: str
    ) -> bool:
        """Filter out role-irrelevant benchmark keywords from market payloads."""
        token = re.sub(r"\s+", " ", str(keyword or "").strip().lower())
        if not token:
            return False

        if re.search(
            r"\b(communication|collaboration|stakeholder|teamwork|leadership|decision[- ]making|problem solving)\b",
            token,
        ):
            return False

        bucket = self._infer_industry_bucket(
            inferred_role=inferred_role,
            resume_text=resume_text,
        )
        disallowed_by_bucket = {
            "design": [
                r"\b(api|scaffolding|boilerplate|debug|test case|unit test|integration test|documentation writing)\b",
                r"\b(code generation|code review|system architecture|microservices|devops|ci/cd)\b",
                r"\b(llm integration|fine[- ]tuning|security and compliance|performance optimization)\b",
                r"\b(tableau|power bi|data analysis|data engineering|machine learning|sql|etl|pandas|numpy)\b",
                r"\b(crm|erp|salesforce|hubspot|stakeholder management)\b",
                r"\b(excel|microsoft office|reporting|budgeting|strategic planning|process improvement)\b",
            ],
            "graphic_design": [
                r"\b(api|scaffolding|boilerplate|debug|test case|unit test|integration test|documentation writing)\b",
                r"\b(code generation|code review|system architecture|microservices|devops|ci/cd|kubernetes|docker)\b",
                r"\b(llm integration|fine[- ]tuning|security and compliance|performance optimization)\b",
                r"\b(tableau|power bi|data analysis|data engineering|machine learning|sql|etl|pandas|numpy|statistics)\b",
                r"\b(crm|erp|salesforce|hubspot|stakeholder management|project management|jira|agile)\b",
                r"\b(python|java|javascript|typescript|react|node\.js|golang|rust)\b",
                r"\b(excel|microsoft office|google workspace|reporting|budgeting|strategic planning)\b",
                r"\b(automation|process improvement|digital transformation|data visualization)\b",
            ],
            "data": [
                r"\b(figma|sketch|adobe xd|photoshop|illustrator|indesign|wireframing|design systems?)\b",
            ],
            "software": [
                r"\b(figma|sketch|adobe xd|photoshop|illustrator|indesign|wireframing|user research|ui/ux)\b",
            ],
            "product": [
                r"\b(boilerplate code|api scaffolding|test case generation)\b",
            ],
            "marketing": [
                r"\b(boilerplate code|api scaffolding|test case generation|system architecture)\b",
            ],
        }
        for pattern in disallowed_by_bucket.get(bucket, []):
            if re.search(pattern, token):
                return False

        return True

    def _filter_role_relevant_benchmark_terms(
        self,
        benchmark: List[tuple[str, str, str]],
        inferred_role: str,
        resume_text: str,
    ) -> List[tuple[str, str, str]]:
        """Remove role-irrelevant benchmark terms before missing-keyword scoring."""
        filtered: List[tuple[str, str, str]] = []
        for keyword, priority, frequency in benchmark:
            if not self._is_role_relevant_keyword(
                keyword=keyword,
                inferred_role=inferred_role,
                resume_text=resume_text,
            ):
                continue
            filtered.append((keyword, priority, frequency))
        return filtered

    def _sanitize_market_trends_for_role(
        self, market_trends: MarketTrends, inferred_role: str, resume_text: str
    ) -> MarketTrends:
        """Keep market payload strictly aligned with inferred resume role."""
        if not market_trends:
            return market_trends

        market_role = market_trends.inferred_role or ""
        roles_match = self._roles_are_compatible(inferred_role, market_role)
        if inferred_role and (not market_role or not roles_match):
            market_trends.inferred_role = inferred_role
            market_trends.role_confidence = min(
                self._extract_numeric_percentage(market_trends.role_confidence), 45
            )

        future_outlook = dict(market_trends.future_outlook or {})
        for key in [
            "ai_resistant_skills",
            "ai_augmented_skills",
            "obsolete_skills",
            "emerging_skills",
            "displacement_drivers",
        ]:
            values = future_outlook.get(key, [])
            if isinstance(values, list):
                future_outlook[key] = [
                    value
                    for value in values
                    if self._is_role_relevant_keyword(value, inferred_role, resume_text)
                ]

        latest_keywords = future_outlook.get("latest_role_keywords", {})
        if isinstance(latest_keywords, dict):
            for key in ["must_have", "emerging", "declining"]:
                values = latest_keywords.get(key, [])
                if isinstance(values, list):
                    latest_keywords[key] = [
                        value
                        for value in values
                        if self._is_role_relevant_keyword(
                            value, inferred_role, resume_text
                        )
                    ]
            future_outlook["latest_role_keywords"] = latest_keywords

        def sanitize_tools(raw_tools: Any) -> List[Dict[str, Any]]:
            if not isinstance(raw_tools, list):
                return []
            cleaned: List[Dict[str, Any]] = []
            for item in raw_tools:
                if isinstance(item, str):
                    keyword_blob = item
                    normalized_item = {"tool": item}
                elif isinstance(item, dict):
                    keyword_blob = " ".join(
                        [
                            str(item.get("tool") or item.get("name") or ""),
                            str(item.get("impact") or ""),
                            str(item.get("why_reduces_jobs") or ""),
                        ]
                    )
                    normalized_item = item
                else:
                    continue
                if not self._is_role_relevant_keyword(
                    keyword_blob, inferred_role, resume_text
                ):
                    continue
                cleaned.append(normalized_item)
            return cleaned[:20]

        future_outlook["ai_tools_affecting_role"] = sanitize_tools(
            future_outlook.get("ai_tools_affecting_role", [])
        )
        if "ai_tools_to_master" in future_outlook:
            future_outlook["ai_tools_to_master"] = sanitize_tools(
                future_outlook.get("ai_tools_to_master", [])
            )
        if isinstance(future_outlook.get("ai_adaptation_strategy"), str):
            future_outlook["ai_adaptation_strategy"] = self._sanitize_role_strategy_text(
                strategy=future_outlook.get("ai_adaptation_strategy", ""),
                inferred_role=inferred_role,
            )

        market_trends.future_outlook = future_outlook

        ai_impact = market_trends.ai_impact
        ai_impact.ai_resistant_skills = future_outlook.get("ai_resistant_skills", [])
        ai_impact.ai_augmented_skills = future_outlook.get("ai_augmented_skills", [])
        ai_impact.obsolete_skills = future_outlook.get("obsolete_skills", [])
        ai_impact.emerging_skills = future_outlook.get("emerging_skills", [])
        ai_impact.ai_tools_affecting_role = future_outlook.get(
            "ai_tools_affecting_role", []
        )
        ai_impact.ai_adaptation_strategy = future_outlook.get(
            "ai_adaptation_strategy", ""
        )

        if isinstance(market_trends.pivot_recommendations, list):
            normalized_pivots: List[Dict[str, Any]] = []
            compatible_pivots: List[Dict[str, Any]] = []
            adjacent_pivots: List[Dict[str, Any]] = []
            for raw_item in market_trends.pivot_recommendations:
                if not isinstance(raw_item, dict):
                    continue
                role_name = re.sub(
                    r"\s+", " ", str(raw_item.get("role") or "")
                ).strip()
                if not role_name:
                    continue
                item = dict(raw_item)
                item["role"] = role_name
                if isinstance(item.get("transferable_skills"), list):
                    item["transferable_skills"] = [
                        str(skill).strip()
                        for skill in item.get("transferable_skills", [])
                        if str(skill).strip()
                    ][:8]
                if isinstance(item.get("skills_to_develop"), list):
                    item["skills_to_develop"] = [
                        str(skill).strip()
                        for skill in item.get("skills_to_develop", [])
                        if str(skill).strip()
                    ][:8]
                normalized_pivots.append(item)
                if self._roles_are_compatible(inferred_role, role_name):
                    compatible_pivots.append(item)
                else:
                    adjacent_pivots.append(item)
            # Keep compatible pivots first, but include adjacent pivots so users
            # can still see role suggestions instead of an empty section.
            market_trends.pivot_recommendations = (
                compatible_pivots + adjacent_pivots
            )[:5]

        return market_trends

    def _sanitize_role_strategy_text(self, strategy: str, inferred_role: str) -> str:
        """Remove obviously role-irrelevant adaptation lines while preserving source text."""
        raw = re.sub(r"\s+", " ", str(strategy or "")).strip()
        if not raw:
            return ""
        bucket = self._infer_industry_bucket(
            inferred_role=inferred_role,
            resume_text="",
        )
        disallowed_by_bucket = {
            "design": [
                r"\b(api scaffolding|boilerplate code|test case generation|microservices|llm fine[- ]tuning)\b",
            ],
            "data": [
                r"\b(figma|sketch|adobe xd|wireframing|design systems?)\b",
            ],
            "software": [
                r"\b(photoshop|illustrator|indesign|wireframing|user research)\b",
            ],
            "default": [
                r"\b(api scaffolding|boilerplate code generation|test case generation|microservices)\b",
            ],
        }
        lines = [
            re.sub(r"\s+", " ", segment).strip(" -")
            for segment in re.split(r"(?:\n|(?<=[.!?])\s+)", raw)
            if re.sub(r"\s+", " ", segment).strip(" -")
        ]
        if not lines:
            return raw
        filtered: List[str] = []
        for line in lines:
            lowered = line.lower()
            if any(
                re.search(pattern, lowered)
                for pattern in disallowed_by_bucket.get(bucket, [])
            ):
                continue
            filtered.append(line)
        if not filtered:
            return raw
        return "\n".join(filtered[:6])

    def _format_keyword_display(self, keyword: str) -> str:
        """Format keyword for display without losing common acronym casing."""
        # First strip any markdown syntax
        token = TextCleaner.strip_markdown(str(keyword or ""))
        # Remove any remaining markdown artifacts that strip_markdown missed
        token = re.sub(r"\*{1,2}", "", token)          # stray asterisks
        token = re.sub(r"#{1,6}\s*", "", token)         # stray heading markers
        token = re.sub(r"^[-•·]\s*", "", token)         # leading bullet chars
        token = re.sub(r":\s*$", "", token)              # trailing colons
        token = re.sub(r"\s+", " ", token).strip()
        if not token:
            return ""
        acronym_map = {
            "ui": "UI",
            "ux": "UX",
            "seo": "SEO",
            "sem": "SEM",
            "api": "API",
            "sql": "SQL",
            "aws": "AWS",
            "gcp": "GCP",
            "llm": "LLM",
            "ai": "AI",
            "ci/cd": "CI/CD",
        }
        lowered = token.lower()
        if lowered in acronym_map:
            return acronym_map[lowered]
        return token.title()

    def _extract_projects_from_resume(self, resume_text: str) -> list:
        """Extract individual projects from resume text.

        Returns list of dicts: [{"name": str, "description": str}, ...]
        """
        lines = resume_text.split("\n")

        # Find the projects section start
        from app.services.ats_scorer import SECTION_HEADERS

        project_headers = [v.lower() for v in SECTION_HEADERS.get("projects", [])]
        # All section headers to detect section boundaries
        all_section_patterns = set()
        for variants in SECTION_HEADERS.values():
            all_section_patterns.update(v.lower() for v in variants)

        start_idx = None
        for i, line in enumerate(lines):
            stripped = line.strip().lower().rstrip(":")
            stripped = re.sub(r"[#*_]+", "", stripped).strip()
            if stripped in project_headers:
                start_idx = i + 1
                break

        if start_idx is None:
            return []

        # Find the end of projects section (next section header)
        end_idx = len(lines)
        for i in range(start_idx, len(lines)):
            stripped = lines[i].strip().lower().rstrip(":")
            stripped = re.sub(r"[#*_]+", "", stripped).strip()
            if (
                stripped
                and stripped in all_section_patterns
                and stripped not in project_headers
            ):
                end_idx = i
                break

        # Extract project blocks
        project_lines = lines[start_idx:end_idx]
        projects = []
        current_name = ""
        current_desc_lines: list[str] = []

        for line in project_lines:
            stripped = line.strip()
            if not stripped:
                continue

            is_bullet = stripped.startswith(("-", "•", "·", "*")) and len(stripped) > 3
            is_short_title = len(stripped) < 80 and not is_bullet
            has_emphasis = any(c in line for c in ["**", "##", "__"])

            if is_short_title and not is_bullet and (
                has_emphasis
                or (current_name and not stripped.startswith((" ", "\t")))
            ):
                if current_name:
                    projects.append({
                        "name": re.sub(r"[#*_]+", "", current_name).strip(),
                        "description": " ".join(current_desc_lines).strip(),
                    })
                current_name = stripped
                current_desc_lines = []
            else:
                current_desc_lines.append(re.sub(r"^[-•·*]\s*", "", stripped))

        if current_name:
            projects.append({
                "name": re.sub(r"[#*_]+", "", current_name).strip(),
                "description": " ".join(current_desc_lines).strip(),
            })

        # If no structured projects found, treat entire section as one project
        if not projects and project_lines:
            full_text = " ".join(l.strip() for l in project_lines if l.strip())
            if full_text:
                projects.append({
                    "name": "Projects Section",
                    "description": full_text[:500],
                })

        return projects[:10]

    async def _evaluate_projects_with_llm(
        self, projects: list, resume_text: str,
    ) -> ProjectsEvaluation:
        """Evaluate extracted projects using LLM.

        For each project, get: level, difficulty, required_skills.
        Then cross-reference required_skills against resume text to find
        missing ones.
        """
        import asyncio

        if not projects:
            return ProjectsEvaluation(
                has_projects=False,
                projects=[],
                projects_score=0,
                score_explanation="No projects section found in resume",
            )

        resume_lower = resume_text.lower()
        evaluated: list[ProjectDetail] = []

        try:
            client = OpenAIClient()

            projects_text = ""
            for i, proj in enumerate(projects[:5], 1):
                name = proj.get("name", "Untitled")[:100]
                desc = proj.get("description", "No description")[:300]
                projects_text += f"\nProject {i}: {name}\nDescription: {desc}\n"

            prompt = (
                "You are an expert technical recruiter evaluating resume projects.\n\n"
                "Analyze each project and return a JSON array. For EACH project, determine:\n"
                '1. level: "beginner", "intermediate", or "advanced"\n'
                "2. difficulty: 1-10 scale (1=trivial, 5=moderate, 10=cutting-edge)\n"
                "3. required_skills: list of 5-10 specific technologies, tools, or skills needed\n\n"
                f"PROJECTS TO EVALUATE:\n{projects_text}\n\n"
                "Return ONLY valid JSON (no markdown, no code blocks):\n"
                '{\n  "evaluations": [\n    {\n'
                '      "project_index": 1,\n'
                '      "level": "intermediate",\n'
                '      "difficulty": 5,\n'
                '      "required_skills": ["React", "Node.js", "MongoDB", "REST API", "JWT"],\n'
                '      "summary": "A full-stack web app requiring moderate frontend and backend skills"\n'
                "    }\n  ]\n}"
            )

            result = await asyncio.wait_for(
                client.generate(prompt, temperature=0.0),
                timeout=15.0,
            )

            evals: list = []
            if isinstance(result, dict):
                evals = result.get("evaluations", [])
            elif isinstance(result, list):
                evals = result

            for i, proj in enumerate(projects[:5]):
                eval_data = evals[i] if i < len(evals) else {}

                required_skills = eval_data.get("required_skills", [])
                if not isinstance(required_skills, list):
                    required_skills = []
                required_skills = [str(s) for s in required_skills[:15]]

                missing_skills: list[str] = []
                for skill in required_skills:
                    skill_lower = skill.lower().strip()
                    if not skill_lower:
                        continue
                    found = False
                    for variant in [
                        skill_lower,
                        skill_lower.replace(".", ""),
                        skill_lower.replace(" ", ""),
                    ]:
                        if variant in resume_lower:
                            found = True
                            break
                    if not found:
                        missing_skills.append(skill)

                level = eval_data.get("level", "beginner")
                if level not in ("beginner", "intermediate", "advanced"):
                    level = "beginner"

                difficulty = eval_data.get("difficulty", 3)
                try:
                    difficulty = max(1, min(10, int(difficulty)))
                except (ValueError, TypeError):
                    difficulty = 3

                evaluated.append(ProjectDetail(
                    name=proj.get("name", "Untitled")[:100],
                    level=level,
                    difficulty=difficulty,
                    required_skills=required_skills,
                    missing_skills=missing_skills,
                    summary=eval_data.get("summary", "")[:200],
                ))

        except Exception as e:
            print(
                f"[RATING] Project evaluation LLM call failed: "
                f"{type(e).__name__}: {e}"
            )
            for proj in projects[:5]:
                evaluated.append(ProjectDetail(
                    name=proj.get("name", "Untitled")[:100],
                    level="beginner",
                    difficulty=3,
                    required_skills=[],
                    missing_skills=[],
                    summary="Could not evaluate (LLM unavailable)",
                ))

        # Calculate projects score
        if not evaluated:
            score = 0
            explanation = "No projects found"
        else:
            avg_difficulty = sum(p.difficulty for p in evaluated) / len(evaluated)
            level_scores = {"beginner": 1, "intermediate": 2, "advanced": 3}
            avg_level = (
                sum(level_scores.get(p.level, 1) for p in evaluated) / len(evaluated)
            )
            count_score = min(70, 30 + len(evaluated) * 13)
            diff_bonus = min(20, int(avg_difficulty * 2))
            level_bonus = min(10, int(avg_level * 3.3))
            score = min(100, count_score + diff_bonus + level_bonus)
            avg_level_label = ["", "beginner", "intermediate", "advanced"][
                min(3, max(1, round(avg_level)))
            ]
            explanation = (
                f"{len(evaluated)} project(s) evaluated. "
                f"Average difficulty: {avg_difficulty:.1f}/10, "
                f"average level: {avg_level_label}"
            )

        return ProjectsEvaluation(
            has_projects=True,
            projects=evaluated,
            projects_score=score,
            score_explanation=explanation,
        )

    @staticmethod
    def _keyword_in_text(keyword: str, text: str) -> bool:
        """Check if *keyword* appears in *text* using word-boundary matching.

        Handles special chars in keywords like "ci/cd", "node.js", "c++" by
        escaping them for regex, then using ``\\b`` boundaries where possible.
        Falls back to simple substring match when the keyword starts/ends with
        non-word characters (e.g. "c++").
        """
        if not keyword or not text:
            return False
        escaped = re.escape(keyword)
        # Use word boundaries when keyword edges are word characters
        prefix = r"\b" if re.match(r"\w", keyword[0]) else ""
        suffix = r"\b" if re.match(r"\w", keyword[-1]) else ""
        return bool(re.search(prefix + escaped + suffix, text))

    def _is_keyword_candidate(self, token_lower: str) -> bool:
        """Filter out sentence fragments that are not true keywords."""
        noisy_prefixes = (
            "created ",
            "managed ",
            "led ",
            "built ",
            "developed ",
            "responsible ",
            "worked ",
        )
        if any(token_lower.startswith(prefix) for prefix in noisy_prefixes):
            return False
        if any(phrase in token_lower for phrase in [" years ", "month", "experience"]):
            return False
        if len(token_lower.split()) > 4:
            return False
        return True

    def _looks_like_skill_token(self, token_lower: str) -> bool:
        """Check whether a token extracted from a Skills section is plausible.

        Accepts tokens from the known skill lexicon AND any short multi-word
        phrase that looks like a real skill (not a sentence fragment, publication,
        or language proficiency label).
        """
        if token_lower in (getattr(self.scorer, "skill_lexicon", []) or []):
            return True

        blocked_terms = {
            "about me",
            "selected publications",
            "publications",
            "languages",
            "native",
            "bilingual",
            "conversational",
            "reading",
            "professional skills",
        }
        if token_lower in blocked_terms:
            return False
        if any(bad in token_lower for bad in ["publication", "patent", "language", "internspeech", "iclr", "icassp"]):
            return False

        # Accept any token that's 2-4 words and doesn't look like a sentence
        # fragment. This allows non-tech skills like "Patient Care", "EMR Systems",
        # "Financial Modeling", "HIPAA Compliance" etc.
        words = token_lower.split()
        if 1 <= len(words) <= 4:
            # Reject sentence fragments starting with verbs
            verb_starts = {"created", "managed", "led", "built", "developed", "worked",
                           "responsible", "assisted", "helped", "served", "performed"}
            if words[0] in verb_starts:
                return False
            # Reject tokens that are just numbers or single common words
            common_words = {"and", "the", "for", "with", "from", "this", "that", "also"}
            if token_lower in common_words:
                return False
            return True

        return False

    # ─────────────────────────────────────────────────────────────────────────
    # LLM-based scoring helpers (Content Quality + Skills)
    # ─────────────────────────────────────────────────────────────────────────

    def _get_score_cache_key(self, resume_text: str, score_type: str) -> str:
        """Return a stable cache key for a resume + score type."""
        h = hashlib.sha256((resume_text or "").encode("utf-8", errors="replace")).hexdigest()[:20]
        return f"{score_type}:{h}"

    async def _compute_llm_content_score(
        self,
        resume_text: str,
        inferred_role: str,
        grammar_errors: Optional[List] = None,
        user_context: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        Score content quality via LLM rubric (temperature=0) for semantic understanding.
        Returns a dict with 'score' (int) and optional fields:
          interview_readiness, interview_readiness_reason, criteria,
          overall_feedback, top_3_priorities, evaluation_context.
        Deterministic heuristic is used as fallback only if LLM call fails.
        """
        import asyncio

        cache_key = self._get_score_cache_key(resume_text, "content")
        if cache_key in RatingService._score_cache:
            cached = RatingService._score_cache[cache_key]
            if isinstance(cached, dict):
                return cached
            return {"score": cached}

        ctx = user_context or {}
        target_industry = ctx.get("industry", "")
        target_experience = ctx.get("experience", "")

        try:
            prompt = PromptBuilder.build_content_quality_scoring_prompt(
                resume_text=resume_text,
                inferred_role=inferred_role,
                user_context=user_context,
                target_industry=target_industry,
                target_experience=target_experience,
            )
            scoring_client = OpenAIClient()
            result = await asyncio.wait_for(
                scoring_client.generate(prompt, temperature=0.0),
                timeout=25.0,
            )

            # Parse rubric total — prefer explicit total_score, then sum criteria
            total = None
            content_detail = {}
            if isinstance(result, dict):
                total = result.get("total_score")
                if total is None:
                    criteria = result.get("criteria", {})
                    if criteria:
                        total = sum(
                            int(v.get("score", 0))
                            for v in criteria.values()
                            if isinstance(v, dict)
                        )

                # Extract new industry-aware fields
                content_detail = {
                    "interview_readiness": result.get("interview_readiness"),
                    "interview_readiness_reason": result.get("interview_readiness_reason"),
                    "criteria": result.get("criteria"),
                    "overall_feedback": result.get("overall_feedback"),
                    "top_3_priorities": result.get("top_3_priorities"),
                    "evaluation_context": {
                        "role": result.get("role_evaluated_against", inferred_role),
                        "industry": result.get("industry_evaluated_against", target_industry),
                        "experience": result.get("experience_level", target_experience),
                    },
                }

            if total is not None:
                llm_score = max(0, min(100, int(total)))
                out = {"score": llm_score, **content_detail}
                RatingService._score_cache[cache_key] = out
                return out

        except Exception as e:
            print(f"[RATING] LLM content score failed ({type(e).__name__}: {e}), using deterministic fallback")

        # Fallback: deterministic heuristic (only used when LLM fails)
        scoring = self.scorer.score_resume(resume_text)
        deterministic = self._compute_content_quality_score(
            resume_text=resume_text,
            scoring=scoring,
            grammar_errors=grammar_errors,
        )
        out = {"score": deterministic}
        RatingService._score_cache[cache_key] = out
        return out

    async def _compute_llm_skills_score(
        self,
        resume_text: str,
        inferred_role: str,
        keywords_analysis: "KeywordsAnalysis",
        user_context: Dict[str, Any] = None,
    ) -> int:
        """
        Score skills & keywords via LLM rubric (temperature=0) for semantic understanding.
        Deterministic heuristic is used as fallback only if LLM call fails.
        Results are cached per resume hash to guarantee same-resume → same-score.
        """
        import asyncio

        cache_key = self._get_score_cache_key(resume_text, "skills")
        if cache_key in RatingService._score_cache:
            return RatingService._score_cache[cache_key]

        try:
            # Pass benchmark keywords as context so LLM knows what matters for this role
            benchmark = self._deterministic_role_keyword_benchmark(
                inferred_role=inferred_role,
                resume_text=resume_text,
            )
            prompt = PromptBuilder.build_skills_scoring_prompt(
                resume_text=resume_text,
                inferred_role=inferred_role,
                benchmark_keywords=benchmark,
                user_context=user_context,
            )
            scoring_client = OpenAIClient()
            result = await asyncio.wait_for(
                scoring_client.generate(prompt, temperature=0.0),
                timeout=20.0,
            )

            total = None
            if isinstance(result, dict):
                total = result.get("total_score")
                if total is None:
                    criteria = result.get("criteria", {})
                    if criteria:
                        total = sum(
                            int(v.get("score", 0))
                            for v in criteria.values()
                            if isinstance(v, dict)
                        )
            if total is not None:
                llm_score = max(0, min(100, int(total)))
                RatingService._score_cache[cache_key] = llm_score
                return llm_score

        except Exception as e:
            print(f"[RATING] LLM skills score failed ({type(e).__name__}: {e}), using deterministic fallback")

        # Fallback: deterministic heuristic (only used when LLM fails)
        deterministic = self._compute_skills_keywords_score(
            resume_text=resume_text,
            keywords_analysis=keywords_analysis,
            inferred_role=inferred_role,
        )
        RatingService._score_cache[cache_key] = deterministic
        return deterministic

    async def _compute_ats_compatibility_score(
        self,
        resume_text: str,
        keywords_analysis: KeywordsAnalysis,
        inferred_role: str,
        user_context: Dict[str, Any] = None,
    ) -> int:
        """
        ATS compatibility score. Uses deterministic keyword matching when role
        is in our keyword database; falls back to LLM evaluation when it's not
        (keyword_pool == 'default').
        """
        keyword_pool = keywords_analysis.keyword_pool or ""
        if keyword_pool == "default":
            return await self._compute_llm_ats_score(resume_text, inferred_role, user_context)

        present_count = len(keywords_analysis.present or [])
        missing_items = keywords_analysis.missing or []
        missing_count = len(missing_items)
        total = present_count + missing_count

        if total <= 0:
            return 15

        # Base score = keyword coverage ratio
        base_score = (present_count / total) * 100

        # Priority-weighted penalty: penalise harder for missing High-priority keywords
        high_missing = sum(1 for m in missing_items if (m.priority or "").lower() == "high")
        medium_missing = sum(1 for m in missing_items if (m.priority or "").lower() == "medium")

        if total > 0:
            high_missing_ratio = high_missing / total
            if high_missing_ratio >= 0.30:
                base_score -= 5
            elif high_missing_ratio >= 0.15:
                base_score -= 2

        # Breadth bonus for having many keywords present
        if present_count >= 30:
            base_score += 5
        elif present_count >= 15:
            base_score += 3
        elif present_count >= 8:
            base_score += 1

        score = int(round(base_score))
        return max(0, min(100, score))

    async def _compute_llm_ats_score(
        self,
        resume_text: str,
        inferred_role: str,
        user_context: Dict[str, Any] = None,
    ) -> int:
        """LLM-based ATS scoring fallback for roles not in keyword database.
        Brutally honest, no sugarcoating."""
        ctx = user_context or {}
        role = ctx.get("target_role") or inferred_role or "the target role"
        industry = ctx.get("industry", "")
        experience = ctx.get("experience", "")

        exp_map = {'0': 'fresher', '1': '0-1 years', '2': '1-3 years', '5': '3-5 years', '7': '5-8 years', '10': '8+ years'}
        exp_label = exp_map.get(experience, experience) if experience else ""

        context_parts = [f"Role: {role}"]
        if industry:
            context_parts.append(f"Industry: {industry}")
        if exp_label:
            context_parts.append(f"Experience level: {exp_label}")
        context_str = " | ".join(context_parts)

        prompt = f"""You are a ruthlessly honest ATS (Applicant Tracking System) scoring engine. Your job is to evaluate how well this resume would perform when parsed and scored by real-world ATS software.

CONTEXT: {context_str}

Score this resume's ATS compatibility on a scale of 0-100. Be brutally honest — no sugarcoating, no inflating scores to be nice.

Evaluate these ATS factors:
1. **Keyword presence**: Does the resume contain the critical technical skills, tools, and domain terms that ATS filters for this role?
2. **Format compatibility**: Is the layout ATS-parseable? (Simple headers, no tables/columns/graphics, standard section names)
3. **Role-specific terminology**: Does the candidate use the exact industry jargon and job-title-specific language that recruiters search for?
4. **Quantified achievements**: Are accomplishments backed by numbers? ATS and recruiters both prioritize measurable impact.
5. **Completeness**: Does the resume cover expected sections (contact, summary, experience, education, skills)?

IMPORTANT RULES:
- A mediocre resume for this role should score 40-55
- A genuinely strong, keyword-optimized resume scores 75-90
- Only truly exceptional, perfectly tailored resumes score above 90
- Generic or poorly targeted resumes score below 35
- Do NOT be generous. Most resumes are NOT great.

RESUME TEXT:
{resume_text[:6000]}

Return ONLY a JSON object with this exact format:
{{"ats_score": <integer 0-100>}}"""

        try:
            from ..utils.openai_client import get_openai_client
            client = get_openai_client()
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=50,
            )
            raw = response.choices[0].message.content.strip()
            import json, re
            json_match = re.search(r'\{[^}]+\}', raw)
            if json_match:
                data = json.loads(json_match.group())
                score = int(data.get("ats_score", 30))
                return max(0, min(100, score))
        except Exception as e:
            print(f"⚠️  LLM ATS fallback failed: {e}")
        return 30  # Conservative fallback

    def _compute_content_quality_score(
        self,
        resume_text: str,
        scoring: ScoringResult,
        grammar_errors: Optional[List[GrammarErrorDetail]] = None,
    ) -> int:
        """Deterministic content quality score with penalties and bonuses."""
        text = resume_text or ""
        normalized = text.lower()
        score = 100

        # --- Word count ---
        words = re.findall(r"\b[\w\+#\/\.-]+\b", text)
        word_count = len(words)
        if word_count < 160:
            score -= 10
        elif word_count < 250:
            score -= 6
        elif word_count < 350:
            score -= 3

        # --- Required sections ---
        has_experience = bool(re.search(r"\b(experience|work experience|employment)\b", normalized))
        has_skills = bool(re.search(r"\b(skills|technical skills|core competencies)\b", normalized))
        has_education = bool(re.search(r"\b(education|degree|university|college)\b", normalized))
        if not has_experience:
            score -= 15
        if not has_skills:
            score -= 8
        if not has_education:
            score -= 5

        # --- Bullet points (expanded detection) ---
        bullets = re.findall(
            r"^\s*(?:[-*•\u2022\u2023\u25E6\u25AA\u25B8\u25BA\u2043\u2219>]|\d{1,2}[.)]\s|[a-zA-Z][.)]\s|[ivxIVX]+[.)]\s)\s*\S+",
            text,
            re.MULTILINE,
        )
        bullet_count = len(bullets)
        if bullet_count < 4:
            score -= 8
        elif bullet_count < 8:
            score -= 5
        elif bullet_count < 12:
            score -= 2

        # --- Metrics in bullets (expanded patterns) ---
        _METRIC_RE = re.compile(
            r"("
            r"\d+%"                                     # 50%
            r"|\$[\d,.]+[KkMmBb]?"                      # $5M, $2.5K, $100,000
            r"|\d{1,3}(?:,\d{3})+"                      # 100,000  1,500
            r"|\d+\+?"                                   # 50, 50+
            r"|\d+[xX]"                                  # 10x
            r"|\d+\s*(?:ms|sec|seconds|minutes|hrs)"     # 500ms, 3 seconds
            r"|\d+-\d+%"                                 # 10-15%
            r"|\d+\s*(?:percent|per\s*cent)"             # 40 percent
            r"|\d+\s*(?:million|billion|thousand)"       # 5 million
            r"|\d+\s*(?:users|customers|projects|teams|months|years|clients|employees|members|records|transactions|stakeholders|endpoints|requests|applications|departments|platforms|pipelines|deployments|releases)"
            r")",
            re.IGNORECASE,
        )
        metrics_in_bullets = sum(1 for line in bullets if _METRIC_RE.search(line))
        metric_ratio = 0.0
        if bullet_count > 0:
            metric_ratio = metrics_in_bullets / bullet_count
            if metric_ratio < 0.2:
                score -= 8
            elif metric_ratio < 0.35:
                score -= 4

        # --- Action verbs (expanded list) ---
        _STRONG_VERBS = [
            "achieved", "led", "built", "designed", "improved", "optimized",
            "developed", "delivered", "launched", "reduced", "increased",
            "managed", "created", "implemented", "spearheaded", "streamlined",
            "coordinated", "analyzed", "executed", "established", "transformed",
            "negotiated", "mentored", "automated", "orchestrated",
        ]
        strong_verb_count = sum(
            1 for v in _STRONG_VERBS
            if re.search(rf"\b{re.escape(v)}\b", normalized)
        )
        weak_verb_count = sum(1 for v in ["helped", "assisted", "responsible for", "worked on"] if v in normalized)

        if strong_verb_count < 4:
            score -= 8
        if weak_verb_count >= strong_verb_count and weak_verb_count >= 3:
            score -= 6

        # --- Lexical diversity ---
        unique_words = {w for w in words if len(w) > 3}
        lexical_diversity = (len(unique_words) / max(1, word_count))
        if lexical_diversity < 0.24:
            score -= 6
        elif lexical_diversity < 0.3:
            score -= 3

        # --- Merged / OCR words ---
        merged_words = len(re.findall(r"\b[a-zA-Z]{19,}\b", text))
        score -= min(12, merged_words * 3)

        # --- Grammar errors ---
        errors = grammar_errors if grammar_errors is not None else self._detect_grammar_errors(text)
        major_errors = sum(
            1
            for issue in errors
            if str(issue.severity or "").lower() in {"major", "critical"}
        )
        minor_errors = sum(
            1
            for issue in errors
            if str(issue.severity or "").lower() == "minor"
        )
        score -= min(12, major_errors * 3 + int(minor_errors * 0.5))

        # --- Section quality checks ---
        if scoring.section_scores.get("summary", 0) < 45:
            score -= 4
        if scoring.section_scores.get("education", 0) < 40:
            score -= 4

        # --- Bonuses for exceeding thresholds ---
        if word_count >= 500:
            score += 3
        if bullet_count >= 15:
            score += 3
        if bullet_count > 0 and metric_ratio >= 0.50:
            score += 3
        if strong_verb_count >= 6:
            score += 3
        if scoring.section_scores.get("experience", 0) >= 75:
            score += 3
        if scoring.section_scores.get("skills", 0) >= 80:
            score += 2

        return max(0, min(100, score))

    def _compute_skills_keywords_score(
        self, resume_text: str, keywords_analysis: KeywordsAnalysis, inferred_role: str
    ) -> int:
        """Skills & keywords score aligned with the displayed keywords_analysis."""
        text = resume_text or ""
        normalized = text.lower()

        present = keywords_analysis.present or []
        present_set = {
            re.sub(r"\s+", " ", str(item.keyword or "").lower()).strip()
            for item in present
            if str(item.keyword or "").strip()
        }
        present_count = len(present_set)
        missing_items = keywords_analysis.missing or []
        missing_count = len(missing_items)
        total = present_count + missing_count

        if total <= 0:
            return 20

        # Base score = keyword coverage ratio (same data the user sees)
        score = int(round((present_count / total) * 100))

        # Reward breadth
        score += min(10, int(present_count * 0.4))

        # Evidence score: skills should appear in accomplishment-heavy lines
        evidence_lines = [
            line.lower()
            for line in text.splitlines()
            if line.strip()
            and (
                line.strip().startswith(("-", "*", "•"))
                or re.search(r"\d+%|\$\d+|\d+x|\d+\+?", line)
            )
        ]
        evidence_hits = 0
        for token in list(present_set)[:50]:
            if any(re.search(rf"\b{re.escape(token)}\b", line) for line in evidence_lines):
                evidence_hits += 1
        evidence_ratio = evidence_hits / max(1, min(50, present_count))
        score += min(8, int(round(evidence_ratio * 8)))

        # Priority-weighted penalty for missing High-priority keywords
        high_missing = sum(1 for m in missing_items if (m.priority or "").lower() == "high")
        if total > 0:
            high_ratio = high_missing / total
            if high_ratio >= 0.30:
                score -= 8
            elif high_ratio >= 0.15:
                score -= 4

        if present_count < 6:
            score -= 6
        elif present_count < 10:
            score -= 3

        # Penalize keyword dumps (high count but low evidence)
        if present_count >= 30 and evidence_ratio < 0.20:
            score -= 6
        elif present_count >= 20 and evidence_ratio < 0.25:
            score -= 3

        # Role-specific penalties
        role = (inferred_role or "").lower()
        if "designer" in role and not re.search(r"\b(figma|illustrator|typography|branding|adobe|portfolio|sketch|wireframe)\b", normalized):
            score -= 6
        if "engineer" in role and not re.search(r"\b(git|api|aws|docker|python|java|javascript|kubernetes|golang|rust|sql)\b", normalized):
            score -= 6
        if ("data" in role or "machine learning" in role or "ml " in role) and not re.search(
            r"\b(python|sql|machine learning|statistics|pandas|numpy|tensorflow|pytorch|scikit)\b", normalized
        ):
            score -= 6
        if "product" in role and not re.search(
            r"\b(roadmap|stakeholder|agile|user research|jira|product strategy|scrum)\b", normalized
        ):
            score -= 6
        if "market" in role and not re.search(
            r"\b(seo|sem|analytics|content marketing|campaign|google analytics|social media)\b", normalized
        ):
            score -= 6

        return max(0, min(100, score))

    def _infer_keyword_category(self, keyword: str) -> str:
        """Infer keyword category for UI chips."""
        lowered = keyword.lower()
        tool_signals = {
            "figma",
            "photoshop",
            "illustrator",
            "indesign",
            "after effects",
            "sketch",
            "framer",
            "tableau",
            "power bi",
            "aws",
            "docker",
            "kubernetes",
            "react",
            "node.js",
        }
        method_signals = {
            "design system",
            "wireframing",
            "prototyping",
            "user research",
            "a/b testing",
            "analytics",
            "machine learning",
        }
        if lowered in tool_signals:
            return "Tool"
        if lowered in method_signals:
            return "Methodology"
        if "design" in lowered or "marketing" in lowered or "branding" in lowered:
            return "Industry"
        return "Technical"

    def _infer_keyword_strength(
        self, keyword: str, resume_lower: str, matched_set: set[str]
    ) -> str:
        """Estimate strength by presence depth in resume."""
        lowered = keyword.lower()
        if lowered in matched_set:
            return "Strong"
        occurrences = resume_lower.count(lowered)
        return "Strong" if occurrences >= 2 else "Weak"

    def _get_grade(self, score: int) -> str:
        """Convert score to grade."""
        if score >= 90:
            return "A+"
        elif score >= 85:
            return "A"
        elif score >= 80:
            return "A-"
        elif score >= 75:
            return "B+"
        elif score >= 70:
            return "B"
        elif score >= 65:
            return "B-"
        elif score >= 60:
            return "C+"
        elif score >= 55:
            return "C"
        elif score >= 50:
            return "C-"
        elif score >= 40:
            return "D"
        else:
            return "F"

    def _get_verdict(self, score: int) -> str:
        """Get verdict based on score."""
        if score >= 85:
            return "MARKET READY"
        elif score >= 70:
            return "NEEDS WORK"
        elif score >= 55:
            return "MAJOR OVERHAUL"
        else:
            return "UNUSABLE"

    def _extract_job_role(self, resume_text: str, scoring: ScoringResult) -> str:
        """Extract job role/title from resume text using explicit labels, broad title scan, and industry bucket fallback."""
        normalized_text = resume_text or ""
        resume_head = "\n".join(normalized_text.splitlines()[:80])

        # Priority 1: explicit role/title/position labels in resume head
        label_match = re.search(
            r"(?im)^(?:current\s+)?(?:role|title|position|designation)\s*[:\-]\s*([A-Za-z][A-Za-z0-9\s&/\-,]{3,60})$",
            resume_head,
        )
        if label_match:
            candidate = label_match.group(1).strip()
            if candidate and len(candidate) >= 4:
                return re.sub(r"\s+", " ", candidate).title()

        # Priority 2: match known job titles (covers all 42 KB roles + common variants)
        _TITLES = (
            r"(?:senior|sr\.?|lead|principal|staff|junior|jr\.?|chief|head of|vp of|director of)?\s*"
            r"(?:"
            r"software engineer|software developer|full[-\s]?stack (?:developer|engineer)|"
            r"frontend (?:developer|engineer)|backend (?:developer|engineer)|web developer|"
            r"mobile (?:developer|engineer)|ios developer|android developer|"
            r"data scientist|data analyst|data engineer|database administrator|"
            r"machine learning engineer|ml engineer|ai engineer|ai/ml engineer|"
            r"devops engineer|site reliability engineer|sre|platform engineer|"
            r"cloud engineer|cloud architect|solutions architect|"
            r"cybersecurity analyst|security engineer|information security|penetration tester|"
            r"network engineer|systems administrator|it manager|"
            r"product manager|program manager|project manager|scrum master|"
            r"ui/ux designer|ux/ui designer|ux designer|ui designer|product designer|"
            r"graphic designer|visual designer|brand designer|motion designer|creative designer|"
            r"art director|illustrator|creative director|"
            r"business analyst|management consultant|strategy consultant|"
            r"financial analyst|investment banker|portfolio manager|accountant|cpa|"
            r"marketing manager|digital marketing|content strategist|seo specialist|"
            r"sales manager|account executive|business development|"
            r"hr manager|human resources|talent acquisition|recruiter|"
            r"operations manager|supply chain manager|logistics manager|"
            r"mechanical engineer|civil engineer|electrical engineer|chemical engineer|"
            r"biomedical engineer|environmental engineer|"
            r"registered nurse|nurse practitioner|physician assistant|"
            r"physical therapist|occupational therapist|speech therapist|"
            r"clinical psychologist|counselor|social worker|"
            r"teacher|professor|instructional designer|curriculum developer|"
            r"lawyer|attorney|paralegal|legal counsel|"
            r"journalist|content writer|technical writer|editor|"
            r"research scientist|research engineer|"
            r"blockchain developer|smart contract|web3 developer|"
            r"game developer|game designer|"
            r"qa engineer|quality assurance|test engineer|sdet"
            r")"
        )
        title_re = re.compile(rf"\b({_TITLES})\b", re.IGNORECASE)

        # Scan head first, then full text
        for haystack in [resume_head, normalized_text]:
            match = title_re.search(haystack)
            if match:
                return re.sub(r"\s+", " ", match.group(1)).strip().title()

        # Priority 3: use infer_industry_bucket which covers all 42 KB roles
        bucket = infer_industry_bucket(
            role="",
            resume_text=normalized_text,
        )
        if bucket and bucket != "default":
            return bucket.replace("_", " ").title()

        return "Professional"

    def _extract_experience_level(self, resume_text: str, inferred_role: str) -> str:
        """Classify experience into 4 levels using multi-factor analysis.

        Levels:
          Intern/Trainee   — 0-1 year, learning-focused, guided tasks
          Junior/Associate — 0-2 years, executes well-defined tasks independently
          Mid-Level/Specialist — 2-5 years, owns projects, works independently
          Senior           — 5+ years, leads projects, strategic decisions

        Factors beyond years: title keywords, scope of work,
        independence signals, leadership evidence, impact language.
        """
        text = (resume_text or "").lower()
        head = "\n".join(text.splitlines()[:50])
        role_lower = (inferred_role or "").lower()

        # ── Factor 1: Title-based signals ───────────────────────────
        # These carry the most weight — explicit seniority in title
        senior_titles = [
            "principal", "staff", "director", "vp ", "vice president",
            "head of", "chief", "cto", "cio", "cfo", "svp",
            "lead", "team lead", "tech lead", "engineering manager",
            "senior", "sr.", "sr ",
        ]
        intern_titles = ["intern", "trainee", "apprentice", "co-op"]
        junior_titles = ["junior", "jr.", "jr ", "entry level", "entry-level",
                         "associate", "graduate", "fresher"]

        # Check inferred role title first, then resume header
        for source in [role_lower, head]:
            if any(s in source for s in intern_titles):
                return "Intern/Trainee"
            if any(s in source for s in junior_titles):
                return "Junior/Associate"
            if any(s in source for s in senior_titles):
                return "Senior"

        # ── Factor 2: Years of experience ───────────────────────────
        years = None
        years_match = re.search(
            r"(\d{1,2})\+?\s*(?:years?|yrs?)[\s\w]*(?:experience|exp)", text
        )
        if years_match:
            years = int(years_match.group(1))

        # Also try to count distinct employers/date ranges
        date_ranges = re.findall(
            r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|january|february|march|april|may|june|july|august|september|october|november|december)\s*\d{4})\s*(?:[-–—to]+)\s*(present|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|january|february|march|april|may|june|july|august|september|october|november|december)\s*\d{4})",
            text,
        )
        employer_count = len(date_ranges)

        # ── Factor 3: Scope & impact signals (scored 0-10) ─────────
        scope_score = 0

        # Leadership / ownership signals → Senior
        leadership_patterns = [
            r"\b(?:led|architected|spearheaded|directed|oversaw|drove|championed)\b",
            r"\bmanag(?:ed|ing)\s+(?:a\s+)?team\b",
            r"\bmentor(?:ed|ing)\b",
            r"\b(?:hired|recruited|onboarded)\b",
            r"\bcross[- ]functional\b",
            r"\bstrateg(?:y|ic|ically)\b",
            r"\binfluenc(?:ed|ing)\s+(?:decisions?|stakeholders?|strategy)\b",
        ]
        for pat in leadership_patterns:
            if re.search(pat, text):
                scope_score += 1

        # Ownership signals → Mid-Level+
        ownership_patterns = [
            r"\b(?:owned|responsible for|accountable)\b",
            r"\bdesign(?:ed|ing)\s+(?:system|architecture|solution|api)\b",
            r"\b(?:delivered|shipped|launched)\b",
            r"\bimproved\s+\w+\s+by\s+\d+",
            r"\$\d+[KkMmBb]?\b",
            r"\d+%\s*(?:increase|decrease|improvement|reduction|growth)",
        ]
        for pat in ownership_patterns:
            if re.search(pat, text):
                scope_score += 1

        # ── Factor 4: Independence signals ──────────────────────────
        independence_indicators = [
            r"\bindependently\b",
            r"\bend[- ]to[- ]end\b",
            r"\bfull[- ]?stack\b",
            r"\bsole\s+(?:developer|engineer|designer)\b",
            r"\bautonomo(?:us|usly)\b",
        ]
        independence_score = sum(
            1 for pat in independence_indicators if re.search(pat, text)
        )

        # ── Combine factors into final classification ───────────────
        # Years-based baseline
        if years is not None:
            if years < 1:
                baseline = 0  # Intern
            elif years < 2:
                baseline = 1  # Junior
            elif years <= 5:
                baseline = 2  # Mid
            else:
                baseline = 3  # Senior
        else:
            # No explicit years → infer from other signals
            baseline = 2 if scope_score >= 3 else 1  # Default Junior or Mid

        # Adjust based on scope/leadership evidence
        if scope_score >= 5 and baseline < 3:
            baseline = 3  # Strong leadership/impact → Senior
        elif scope_score >= 3 and baseline < 2:
            baseline = 2  # Ownership evidence → Mid-Level
        elif independence_score >= 2 and baseline < 2:
            baseline = 2  # Independence evidence → Mid-Level

        # Multiple employers with metrics → at least Mid
        if employer_count >= 3 and baseline < 2:
            baseline = 2

        levels = ["Intern/Trainee", "Junior/Associate", "Mid-Level/Specialist", "Senior"]
        return levels[min(baseline, 3)]

    def _compute_role_scores(
        self, resume_text: str, scoring: Optional[ScoringResult] = None
    ) -> Dict[str, float]:
        """Compute weighted role scores from role-title and skill evidence."""
        text = (resume_text or "").lower()
        head = "\n".join((resume_text or "").lower().splitlines()[:80])
        skills_lower = [s.lower() for s in (scoring.matched_keywords if scoring else [])]

        role_signals: Dict[str, Dict[str, List[str]]] = {
            "Data Scientist": {
                "strong": [
                    "data scientist",
                    "machine learning",
                    "ml engineer",
                    "model training",
                    "feature engineering",
                    "statistical",
                    "scikit-learn",
                    "tensorflow",
                    "pytorch",
                    "nlp",
                    "computer vision",
                ],
                "support": [
                    "python",
                    "sql",
                    "pandas",
                    "numpy",
                    "airflow",
                    "spark",
                    "experiment",
                    "a/b test",
                ],
            },
            "Data Analyst": {
                "strong": ["data analyst", "business analyst", "data analysis", "business intelligence", "data visualization"],
                "support": ["analytics", "dashboard", "sql", "tableau", "power bi", "excel", "reporting"],
            },
            "Machine Learning Engineer": {
                "strong": ["machine learning engineer", "mlops", "model deployment", "inference"],
                "support": ["pytorch", "tensorflow", "docker", "kubernetes", "python"],
            },
            "Software Engineer": {
                "strong": ["software engineer", "software developer", "backend engineer", "frontend engineer", "full stack"],
                "support": ["api", "javascript", "java", "react", "node", "python", "git"],
            },
            "DevOps Engineer": {
                "strong": ["devops engineer", "site reliability engineer", "sre", "platform engineer"],
                "support": ["kubernetes", "terraform", "ci/cd", "aws", "docker", "infrastructure"],
            },
            "Creative Designer": {
                "strong": ["creative designer", "ui/ux designer", "ux designer", "ui designer", "product designer", "graphic designer", "visual designer", "brand designer", "art director", "motion designer"],
                "support": ["figma", "wireframe", "prototype", "design system", "usability", "photoshop", "illustrator", "indesign", "typography", "branding", "motion graphics"],
            },
        }

        def count_hits(tokens: List[str], haystack: str) -> int:
            return sum(1 for token in tokens if token and token in haystack)

        scores: Dict[str, float] = {}
        for role, signals in role_signals.items():
            strong = signals["strong"]
            support = signals["support"]
            score = 0.0
            score += count_hits(strong, head) * 6.0
            score += count_hits(strong, text) * 3.0
            score += count_hits(support, head) * 2.0
            score += count_hits(support, text) * 1.0
            score += sum(1 for token in strong if token in skills_lower) * 2.5
            score += sum(1 for token in support if token in skills_lower) * 1.2
            scores[role] = score

        return scores

    def _is_role_hint_consistent(
        self, role_hint: str, resume_text: str, scoring: ScoringResult
    ) -> bool:
        """Check if client-side role hint is reasonable. Be permissive — trust the hint
        unless it's completely unrelated to the resume content."""
        normalized_hint = (role_hint or "").strip()
        if not normalized_hint:
            return False
        # If any keyword from the hint appears in the resume, accept it
        hint_tokens = set(normalized_hint.lower().split())
        resume_lower = (resume_text or "").lower()
        if any(len(t) >= 3 and t in resume_lower for t in hint_tokens):
            return True
        # Fallback: accept unless we have zero evidence
        return True

    def _normalize_role_hint(self, role_hint: str) -> str:
        """Normalize role hint to a clean title-cased form."""
        if not role_hint:
            return ""
        cleaned = re.sub(r"\s+", " ", str(role_hint)).strip()
        if len(cleaned) < 3 or len(cleaned) > 80:
            return ""
        canonical = {
            "creative designer": "Creative Designer",
            "ui/ux designer": "Creative Designer",
            "ux/ui designer": "Creative Designer",
            "ux designer": "Creative Designer",
            "ui designer": "Creative Designer",
            "graphic designer": "Creative Designer",
            "visual designer": "Creative Designer",
            "brand designer": "Creative Designer",
            "art director": "Creative Designer",
            "motion designer": "Creative Designer",
            "product designer": "Creative Designer",
            "ml engineer": "Machine Learning Engineer",
            "machine learning engineer": "Machine Learning Engineer",
            "ai engineer": "AI Engineer",
            "ai/ml engineer": "AI/ML Engineer",
            "data scientist": "Data Scientist",
            "data analyst": "Data Analyst",
            "data engineer": "Data Engineer",
            "software engineer": "Software Engineer",
            "software developer": "Software Developer",
            "full stack developer": "Full Stack Developer",
            "full-stack developer": "Full Stack Developer",
            "frontend developer": "Frontend Developer",
            "frontend engineer": "Frontend Engineer",
            "backend developer": "Backend Developer",
            "backend engineer": "Backend Engineer",
            "devops engineer": "DevOps Engineer",
            "sre": "Site Reliability Engineer",
            "site reliability engineer": "Site Reliability Engineer",
            "cloud engineer": "Cloud Engineer",
            "platform engineer": "Platform Engineer",
            "product manager": "Product Manager",
            "project manager": "Project Manager",
            "program manager": "Program Manager",
            "web designer": "Creative Designer",
            "qa engineer": "QA Engineer",
            "sdet": "SDET",
            "cybersecurity analyst": "Cybersecurity Analyst",
            "security engineer": "Security Engineer",
            "business analyst": "Business Analyst",
            "financial analyst": "Financial Analyst",
            "marketing manager": "Marketing Manager",
            "sales manager": "Sales Manager",
            "hr manager": "HR Manager",
            "recruiter": "Recruiter",
            "accountant": "Accountant",
            "cpa": "CPA",
        }
        lowered = cleaned.lower()
        # Strip seniority prefix for canonical lookup
        for prefix in ["senior ", "sr ", "sr. ", "lead ", "principal ", "staff ", "junior ", "jr ", "jr. ", "chief "]:
            if lowered.startswith(prefix):
                base = lowered[len(prefix):]
                if base in canonical:
                    return prefix.strip().title() + " " + canonical[base]
        if lowered in canonical:
            return canonical[lowered]
        return cleaned.title()

    def _estimate_role_confidence(self, resume_text: str, role: str) -> int:
        """Estimate confidence for inferred role from resume evidence."""
        if not resume_text or not role:
            return 55

        role_pattern = re.escape(role)
        matches = re.findall(role_pattern, resume_text, flags=re.IGNORECASE)
        head_text = "\n".join((resume_text or "").splitlines()[:80])
        head_hits = re.findall(role_pattern, head_text, flags=re.IGNORECASE)

        confidence = 58 + min(22, len(matches) * 7) + min(12, len(head_hits) * 6)
        return max(50, min(95, confidence))

    def _merge_with_market_data(
        self, ai_feedback: Dict[str, Any], market_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Merge AI qualitative feedback with real market data from articles."""
        # Never trust market blocks from qualitative feedback; keep only verified market provider payload.
        ai_feedback["market_trends"] = market_data if isinstance(market_data, dict) else {}
        return ai_feedback

    def _get_fallback_feedback(self, job_role: str) -> Dict[str, Any]:
        """Get fallback AI feedback when AI call fails or times out.
        Note: Market trends data is provided separately by the market_data_service.
        """
        return {
            "content_score": 60,
            "strengths": [],
            "weaknesses": [],
            "suggestions": [],
            "market_trends": {},
        }

    def _extract_numeric_percentage(self, value: Any) -> int:
        """Extract numeric value from percentage-like strings."""
        if value is None:
            return 0
        if isinstance(value, (int, float)):
            return max(0, min(100, int(value)))
        match = re.search(r"(\d{1,3})", str(value))
        if not match:
            return 0
        return max(0, min(100, int(match.group(1))))

    def _normalize_sources(self, sources: List[Any]) -> List[Dict[str, str]]:
        """Normalize mixed source payloads into consistent dicts."""
        normalized: List[Dict[str, str]] = []
        for item in sources or []:
            if isinstance(item, str):
                is_url = item.startswith("http://") or item.startswith("https://")
                normalized.append(
                    {
                        "title": item if not is_url else "Reference source",
                        "publisher": "Web source" if is_url else "Knowledge base",
                        "url": item if is_url else "",
                        "published_at": "",
                        "note": "",
                        "reliability": "Medium",
                    }
                )
                continue
            if isinstance(item, dict):
                normalized.append(
                    {
                        "title": str(
                            item.get("title")
                            or item.get("name")
                            or item.get("filename")
                            or "Reference source"
                        ),
                        "publisher": str(item.get("publisher") or "Market research"),
                        "url": str(item.get("url") or ""),
                        "published_at": str(item.get("published_at") or ""),
                        "note": str(item.get("note") or ""),
                        "reliability": str(item.get("reliability") or "Medium"),
                    }
                )
        return normalized


# Singleton instance
rating_service = RatingService()
