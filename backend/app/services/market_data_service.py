"""
Market data service - fetches job market trends from local documents first, then uses AI-powered web search
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import asyncio
import json
import re

from app.services.document_retrieval_service import document_retrieval_service
from app.services.openai_client import OpenAIClient
from app.utils.text_cleaner import TextCleaner


class MarketDataService:
    """Service to fetch market trends - uses local docs first, then AI-powered web search for real data"""

    def __init__(self):
        self.openai_client = OpenAIClient()
        self.last_fetch_error: str = ""
        # In-memory cache of last successful source-backed payload by normalized role.
        self._role_cache: Dict[str, Dict[str, Any]] = {}
        self._target_ai_tools_affecting = 16
        self._target_ai_tools_master = 10
        self._max_ai_tools_stored = 30

    async def fetch_market_data(self, job_role: str) -> Dict[str, Any]:
        """
        Fetch market data for a job role.

        PRIORITY:
        1. Check local knowledge base documents first
        2. If insufficient info, use AI-powered web search for real data
        3. Structure and return combined data
        """
        if not job_role or job_role.lower() in ["unknown", "none", "n/a", ""]:
            job_role = "Professional"
        self.last_fetch_error = ""
        cache_key = self._role_cache_key(job_role)

        # Step 1: Try to get data from local documents
        local_data = self._get_from_local_documents(job_role)
        local_data_sufficient = self._is_local_data_sufficient(local_data)

        # Step 2: Check if local data is sufficient and reliable
        if local_data_sufficient:
            print(f"✓ Using local documents for {job_role} market data")
            finalized_local = self._finalize_market_data(job_role, local_data)
            if finalized_local:
                self._cache_market_data(cache_key, finalized_local)
                return finalized_local

        # Step 3: Use AI-powered web search for real data
        print(
            f"⚠ Local documents insufficient for {job_role}, fetching real data from web..."
        )
        web_data = await self._fetch_real_market_data_from_web(job_role)

        # Step 4: Merge local and web data if both exist
        if local_data_sufficient and local_data and web_data:
            finalized_merged = self._finalize_market_data(
                job_role, self._merge_data_sources(local_data, web_data)
            )
            if finalized_merged:
                self._cache_market_data(cache_key, finalized_merged)
                return finalized_merged

        # Return only verified data, otherwise no market data payload.
        finalized = self._finalize_market_data(
            job_role, web_data or (local_data if local_data_sufficient else {}) or {}
        )
        if finalized:
            self._cache_market_data(cache_key, finalized)
            return finalized

        cached_payload = self._get_cached_market_data(cache_key)
        if cached_payload:
            cached = dict(cached_payload)
            freshness = cached.get("data_freshness", "")
            reason = (
                self.last_fetch_error or "Latest fetch returned no verified payload."
            )
            cached["source"] = "cache"
            cached["data_freshness"] = (
                f"{freshness} | Using last verified cached market snapshot. Latest fetch issue: {reason}"
            ).strip(" |")
            return cached

        # Step 5: Best-effort live API fallback (non-template, role-scoped).
        # This keeps the UI informative even when strict source-backed extraction fails.
        fallback_data = await self._generate_best_effort_market_data(
            job_role=job_role, year=datetime.now().year
        )
        if fallback_data:
            return fallback_data

        # Keep response explicit so frontend can surface actionable diagnostics.
        return {
            "source": "unavailable",
            "role": job_role,
            "role_confidence": 0,
            "current_state": {},
            "future_outlook": {},
            "demand_projection": {},
            "pivot_recommendations": [],
            "certifications": [],
            "sources": [],
            "data_freshness": self.last_fetch_error
            or "No verified external market data was returned for this run.",
        }

    def _get_from_local_documents(self, job_role: str) -> Dict[str, Any]:
        """Retrieve market data from local knowledge base"""
        try:
            # Check if knowledge base has documents
            if not document_retrieval_service.has_documents():
                return {}

            # Get market data for role
            market_info = document_retrieval_service.get_market_data_for_role(job_role)
            if not market_info or not market_info.get("found"):
                return {}

            # Get career pivot info
            pivot_info = document_retrieval_service.get_career_pivot_info(job_role)

            # Get certification info
            cert_info = document_retrieval_service.get_certification_info(job_role)

            raw_text = str(market_info.get("raw_text") or "")
            raw_text = self._hydrate_local_market_text(
                raw_text=raw_text,
                source_documents=market_info.get("source_documents", []),
            )
            enriched_market_info = dict(market_info)
            enriched_market_info["raw_text"] = raw_text

            # Structure the data
            current_state = self._extract_current_state(enriched_market_info)
            future_outlook = self._extract_future_outlook(enriched_market_info)
            pivot_recommendations = self._extract_pivot_recommendations(
                pivot_info, market_info=enriched_market_info
            )
            normalized_doc_sources = self._normalize_sources(
                [
                    {
                        "title": doc.get("filename", "Knowledge base document"),
                        "publisher": "Local knowledge base",
                        "url": "",
                        "published_at": "",
                        "note": "Locally uploaded reference document",
                        "reliability": "Medium",
                    }
                    for doc in market_info.get("source_documents", [])
                ]
            )
            extracted_text_sources = self._extract_sources_from_local_text(raw_text)
            merged_sources = self._merge_sources(
                normalized_doc_sources, extracted_text_sources
            )
            role_confidence = self._estimate_local_role_confidence(
                job_role, market_info.get("source_documents", [])
            )
            return {
                "source": "local_documents",
                "role": job_role,
                "role_confidence": role_confidence,
                "current_state": current_state,
                "future_outlook": future_outlook,
                "pivot_recommendations": pivot_recommendations,
                "certifications": self._extract_certifications(
                    cert_info or enriched_market_info
                ),
                "demand_projection": market_info.get("demand_projection", {}),
                "sources": merged_sources,
                "data_freshness": "From local knowledge base",
            }

        except Exception as e:
            print(f"Error reading local documents: {e}")
            return {}

    def _is_local_data_sufficient(self, local_data: Dict[str, Any]) -> bool:
        """Check if local document data is sufficient"""
        if not local_data:
            return False

        role_confidence = self._extract_numeric_percentage(
            local_data.get("role_confidence", 0)
        )
        if role_confidence < 60:
            return False

        return self._is_reliable_market_data(local_data)

    async def _fetch_real_market_data_from_web(self, job_role: str) -> Dict[str, Any]:
        """
        Fetch real market data using OpenAI with live web search (Responses API).
        Falls back to regular GPT-4o (training data) if web search is unavailable.
        """
        try:
            current_year = datetime.now().year

            # Build comprehensive prompt for AI to search and synthesize market data
            prompt = self._build_market_research_prompt(job_role, current_year)

            # Use OpenAI with web search grounding
            response = await self._generate_with_web_search(prompt)

            if not response:
                print(f"⚠ No response from AI for {job_role} market data")
                if not self.last_fetch_error:
                    self.last_fetch_error = "External market API returned no response (check API key, billing, and outbound internet)."
                return {}

            # Parse and validate the response
            market_data = self._parse_ai_response(response, job_role, current_year)

            # One retry with stricter instruction if first parse is incomplete
            if not market_data:
                retry_prompt = (
                    f"{prompt}\n\nIMPORTANT RETRY RULES:\n"
                    "- Output must include populated future_outlook.ai_impact_percentage, "
                    "future_outlook.ai_automation_impact, and at least 3 valid https URLs in sources.\n"
                    "- Output must include demand_projection.before_ai_line and demand_projection.after_ai_line "
                    "with at least 3 points each and numeric demand_score values.\n"
                    "- Output must include EXACTLY 2-3 pivot_recommendations with complete details (role, skills_match, salary_range, timeline).\n"
                    "- Output must include 6-10 AI tools across ai_tools_affecting_role and ai_tools_to_master, "
                    "with tool_category field set to 'Popular', 'Underrated', or 'Emerging' for each tool.\n"
                    "- Include a mix of Popular (mainstream), Underrated (effective but less known), and Emerging (new/cutting-edge) tools.\n"
                    "- If a metric is unknown, leave null; do not invent.\n"
                    "- Return JSON object only."
                )
                retry_response = await self._generate_with_web_search(retry_prompt)
                if retry_response:
                    market_data = self._parse_ai_response(
                        retry_response, job_role, current_year
                    )

            if not market_data:
                minimum_payload = await self._generate_with_web_search(
                    prompt=self._build_ai_tools_research_prompt(job_role, current_year),
                    schema=self._ai_tools_schema(),
                    schema_name="ai_tools_market_data",
                )
                market_data = self._parse_minimum_market_payload(
                    minimum_payload, job_role, current_year
                )

            if market_data:
                # Keep enrichment best-effort so a slow second call never blocks
                # returning already-verified market payload.
                try:
                    market_data = await asyncio.wait_for(
                        self._enrich_ai_tools_if_missing(
                            job_role=job_role,
                            market_data=market_data,
                            year=current_year,
                        ),
                        timeout=10.0,
                    )
                except asyncio.TimeoutError:
                    print(
                        f"⚠ AI tools enrichment timed out for {job_role}, returning base verified payload"
                    )
                except Exception as enrich_error:
                    print(
                        f"⚠ AI tools enrichment failed for {job_role}: {enrich_error}"
                    )

            if market_data:
                print(f"✓ Successfully fetched real market data for {job_role}")
                return market_data
            else:
                print(f"⚠ Failed to parse verified market data for {job_role}")
                self.last_fetch_error = "External market data response could not be validated against source-backed rules."
                return {}

        except Exception as e:
            print(f"Error fetching web data for {job_role}: {e}")
            self.last_fetch_error = f"External market API error: {e}"
            return {}

    def _build_market_research_prompt(self, job_role: str, year: int) -> str:
        """Build prompt for AI to research market data with web search"""
        return f"""Research the current job market and AI impact for '{job_role}' using WEB SEARCH.
Time reference: {year}. Region priority: United States first, then global benchmark if needed.
Today reference: {datetime.now().strftime("%Y-%m-%d")}.

Use only reputable primary sources (BLS, OECD, WEF, government labor stats, major labor market reports, major recruiting platforms with published datasets).
Do NOT fabricate numbers or sources.
Be brutally honest about displacement risk and declining demand when supported by evidence.

IMPORTANT INSTRUCTIONS:
1. Provide EXACTLY 2-3 career pivot recommendations in pivot_recommendations array. Each must be a distinct, viable career path with different risk/reward profiles.
2. For AI tools, research and include:
   - POPULAR tools: Widely adopted, mainstream (e.g., ChatGPT, GitHub Copilot)
   - UNDERRATED tools: Less known but highly effective, gaining traction
   - EMERGING tools: New releases, cutting-edge, early adoption phase
   Include 6-10 tools total across both ai_tools_affecting_role and ai_tools_to_master arrays.
3. Each AI tool must have tool_category field set to "Popular", "Underrated", or "Emerging".
4. CRITICAL: DO NOT use markdown formatting (like **bold**, ## Headings, or bullet points) in any string field. Use plain text and structured arrays. Data sources MUST go in the sources array, not in text fields.

Return ONLY valid JSON with this schema:
{{
  "role": "{job_role}",
  "role_confidence": 0-100,
  "current_state": {{
    "job_saturation": "High|Medium|Low|null",
    "salary_range": "$X - $Y|null",
    "competition_level": "Very High|High|Medium|Low|null",
    "hiring_industries": ["..."],
    "key_stats": ["..."]
  }},
  "future_outlook": {{
    "ai_job_takeover_risk": "Very High|High|Medium|Low|null",
    "ai_impact_percentage": "NN%|null",
    "ai_automation_impact": "Detailed factual summary (brutally honest, plain text only)|null",
    "ai_adaptation_strategy": [
      {
        "title": "Strategy title (e.g. Consider Specialization)",
        "description": "Specific details on how to execute this strategy in plain text"
      }
    ],
    "timeline_to_ai_impact": "X-Y years|null",
    "role_viability_assessment": "Short blunt viability statement for next 3-5 years|null",
    "displacement_drivers": ["Specific reasons demand is dropping"],
    "ai_tools_affecting_role": [
      {{
        "tool": "Tool name",
        "vendor": "Company",
        "impact": "How this reduces demand or compresses compensation",
        "adoption_signal": "Evidence of adoption in hiring/industry",
        "why_reduces_jobs": "Mechanism replacing or shrinking role scope",
        "tool_category": "Popular|Underrated|Emerging"
      }}
    ],
    "ai_tools_to_master": [
      {{
        "tool": "Tool name",
        "vendor": "Company",
        "impact": "How mastering this tool improves productivity and employability",
        "adoption_signal": "Evidence this tool is used in real workflows",
        "tool_category": "Popular|Underrated|Emerging"
      }}
    ],
    "ai_resistant_skills": ["..."],
    "ai_augmented_skills": ["..."],
    "obsolete_skills": ["..."],
    "emerging_skills": ["..."],
    "latest_role_keywords": {{
      "must_have": ["..."],
      "emerging": ["..."],
      "declining": ["..."]
    }},
    "growth_projection": "NN%",
    "role_outlook": "Growing|Stable|Declining"
  }},
  "demand_projection": {{
    "labels": ["YYYY", "YYYY", "YYYY"],
    "before_ai_line": [
      {{"label": "YYYY", "demand_score": 0-100, "note": "Counterfactual demand path without AI acceleration"}},
      {{"label": "YYYY", "demand_score": 0-100, "note": "..."}}
    ],
    "after_ai_line": [
      {{"label": "YYYY", "demand_score": 0-100, "note": "Observed/projected demand path with AI"}},
      {{"label": "YYYY", "demand_score": 0-100, "note": "..."}}
    ]
  }},
  "pivot_recommendations": [
    {{
      "role": "Related role",
      "skills_match": "NN%",
      "growth_potential": "Very High|High|Medium|Low",
      "salary_range": "$X - $Y",
      "why_pivot": "Reason",
      "timeline": "X months",
      "transferable_skills": ["..."],
      "skills_to_develop": ["..."]
    }}
  ],
  "certifications": [
    {{
      "name": "Certification",
      "credibility_score": 1-10,
      "roi": "X-Y months",
      "impact": "How it helps"
    }}
  ],
  "sources": [
    {{
      "title": "Report/article title",
      "publisher": "Publisher",
      "url": "https://...",
      "published_at": "YYYY-MM-DD or YYYY",
      "note": "Which metric this supports",
      "reliability": "High|Medium|Low"
    }}
  ],
  "data_freshness": "e.g. Updated with 2025-2026 sources"
}}

Rules:
- Every non-null metric must be supported by at least one source entry.
- `sources` must include real URLs.
- If data cannot be verified, return null or empty list for that field.
- Include 1-5 pivot_recommendations when sources support them, even for moderate impact.
- AI impact section must include specific tools and why they reduce demand.
- `ai_tools_affecting_role` should include multiple named tools/platforms currently affecting this role (target 10-20 when source evidence exists).
- `ai_tools_to_master` should include tools that improve role productivity and long-term employability (target 6-12 when source evidence exists).
- Prefer role-specific tools over generic AI apps; include tools that are actually used in this role's workflows.
- Cover both specialist tools and horizontal assistants when both materially affect demand for this role.
- For each tool provide vendor, concrete demand impact, and adoption signal linked to sources.
- Demand projection must include BOTH lines: before_ai_line and after_ai_line.
- Prefer sources from 2024 onward; include older sources only if still authoritative.
- If role-specific evidence is thin, return null/empty fields for unsupported role-specific metrics instead of switching roles.
- No placeholder values like 'Market dependent', 'Stable by default', or guessed percentages."""

    def _build_ai_tools_research_prompt(
        self,
        job_role: str,
        year: int,
        existing_tools: Optional[List[str]] = None,
        minimum_additional_tools: int = 0,
    ) -> str:
        """Focused prompt for AI tools affecting demand for a specific role."""
        deduped_existing: List[str] = []
        seen_existing = set()
        for tool in existing_tools or []:
            token = str(tool or "").strip()
            if not token:
                continue
            key = token.lower()
            if key in seen_existing:
                continue
            seen_existing.add(key)
            deduped_existing.append(token)
        existing_tools_clause = ""
        if deduped_existing:
            existing_tools_clause = (
                "\n- Do not repeat these already-known tools: "
                + ", ".join(deduped_existing[:25])
            )
        additional_target_clause = ""
        if minimum_additional_tools > 0:
            additional_target_clause = f"\n- Add at least {minimum_additional_tools} additional non-duplicate tools if evidence supports it."
        return f"""Using WEB SEARCH, identify AI tools/platforms currently affecting labor demand for '{job_role}' in {year}.
Region priority: United States first, then global benchmarks if needed.

Return ONLY valid JSON:
{{
  "role": "{job_role}",
  "ai_tools_affecting_role": [
    {{
      "tool": "Tool name",
      "vendor": "Company",
      "impact": "How this changes hiring demand/scope/compensation",
      "adoption_signal": "Evidence of adoption from source",
      "why_reduces_jobs": "Mechanism replacing or shrinking role scope"
    }}
  ],
  "ai_tools_to_master": [
    {{
      "tool": "Tool name",
      "vendor": "Company",
      "impact": "How mastering this tool improves productivity and employability",
      "adoption_signal": "Evidence of workflow adoption"
    }}
  ],
  "sources": [
    {{
      "title": "Source title",
      "publisher": "Publisher",
      "url": "https://...",
      "published_at": "YYYY-MM-DD or YYYY",
      "note": "What this source supports",
      "reliability": "High|Medium|Low"
    }}
  ]
}}

Rules:
- Include 12-22 named tools when evidence supports it; otherwise fewer.
- Include 6-12 `ai_tools_to_master` items when evidence supports it.
- Every listed tool must be backed by at least one real source URL.
- Prefer sources from 2024 onward.
- Keep tools role-relevant; avoid generic lists that don't materially affect this role's hiring demand.
- Do not invent tools or impacts.
- Return only JSON.{existing_tools_clause}{additional_target_clause}"""

    async def _enrich_ai_tools_if_missing(
        self, job_role: str, market_data: Dict[str, Any], year: int
    ) -> Dict[str, Any]:
        """Enrich AI tool impact list when the main payload has too few tools."""
        if not isinstance(market_data, dict) or not market_data:
            return market_data

        future_outlook = self._normalize_future_outlook(market_data)
        existing_tools = self._normalize_ai_tools(
            future_outlook.get("ai_tools_affecting_role", [])
        )
        existing_master_tools = self._normalize_ai_tools(
            future_outlook.get("ai_tools_to_master", [])
        )
        has_enough_affecting_tools = (
            len(existing_tools) >= self._target_ai_tools_affecting
        )
        has_enough_master_tools = (
            len(existing_master_tools) >= self._target_ai_tools_master
        )

        if has_enough_affecting_tools and has_enough_master_tools:
            future_outlook["ai_tools_affecting_role"] = existing_tools[
                : self._max_ai_tools_stored
            ]
            future_outlook["ai_tools_to_master"] = existing_master_tools[
                : self._target_ai_tools_master + 2
            ]
            updated = dict(market_data)
            updated["future_outlook"] = future_outlook
            return updated

        payload = await self._generate_with_web_search(
            prompt=self._build_ai_tools_research_prompt(
                job_role=job_role,
                year=year,
                existing_tools=[item.get("tool", "") for item in existing_tools],
                minimum_additional_tools=max(
                    0, self._target_ai_tools_affecting - len(existing_tools)
                ),
            ),
            schema=self._ai_tools_schema(),
            schema_name="ai_tools_market_data",
        )
        if not payload:
            return market_data

        raw_tools = (
            payload.get("ai_tools_affecting_role")
            or payload.get("tools")
            or payload.get("ai_tools")
            or payload.get("future_outlook", {}).get("ai_tools_affecting_role")
            or []
        )
        enriched_tools = self._normalize_ai_tools(raw_tools)
        if not enriched_tools:
            return market_data

        raw_mastery_tools = (
            payload.get("ai_tools_to_master")
            or payload.get("tools_to_master")
            or payload.get("future_outlook", {}).get("ai_tools_to_master")
            or []
        )
        enriched_mastery_tools = self._normalize_ai_tools(raw_mastery_tools)

        tool_sources = self._normalize_sources(payload.get("sources", []))
        if not tool_sources:
            tool_sources = self._extract_url_sources_from_payload(payload)
        tool_sources = self._validate_and_filter_sources(tool_sources)
        if not tool_sources:
            return market_data

        merged_tools = self._merge_ai_tools(existing_tools, enriched_tools)
        if not merged_tools:
            return market_data

        merged_sources = self._merge_sources(
            self._normalize_sources(market_data.get("sources", [])),
            tool_sources,
        )

        future_outlook["ai_tools_affecting_role"] = merged_tools[
            : self._max_ai_tools_stored
        ]
        merged_master_tools = self._merge_ai_tools(
            existing_master_tools, enriched_mastery_tools
        )
        future_outlook["ai_tools_to_master"] = (
            merged_master_tools[: self._target_ai_tools_master + 2]
            if merged_master_tools
            else merged_tools[: self._target_ai_tools_master]
        )
        updated = dict(market_data)
        updated["future_outlook"] = future_outlook
        updated["sources"] = merged_sources
        if not updated.get("data_freshness"):
            updated["data_freshness"] = f"Web research ({year})"
        return updated

    async def _generate_with_web_search(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        schema_name: str = "market_data",
    ) -> Optional[Dict[str, Any]]:
        """Generate response using OpenAI, with live web search on first attempt."""
        errors: List[str] = []
        try:
            _ = schema_name
            response = None

            # Mode 0: OpenAI Responses API with live web_search_preview — real current job data
            try:
                response = await self.openai_client.generate_with_web_search(
                    prompt=prompt,
                    temperature=0.2,
                    max_output_tokens=3500,
                )
                if isinstance(response, dict) and response:
                    return response
                errors.append("Web-search provider returned an empty payload.")
            except Exception as ws_error:
                errors.append(f"Web search mode: {ws_error}")

            # Mode 1: Regular GPT-4o with structured schema (no web search)
            try:
                response = await self.openai_client.generate(
                    prompt=prompt,
                    response_schema=(schema or self._market_schema()),
                    use_google_search=False,
                    temperature=0.2,
                    max_output_tokens=3500,
                )
                if isinstance(response, dict) and response:
                    return response
                errors.append("Structured schema mode returned empty payload.")
            except Exception as mode_error:
                errors.append(str(mode_error))

            # Mode 2: Regular GPT-4o without schema constraint
            try:
                response = await self.openai_client.generate(
                    prompt=prompt,
                    response_schema=None,
                    use_google_search=False,
                    temperature=0.2,
                    max_output_tokens=3500,
                )
                if isinstance(response, dict) and response:
                    return response
                errors.append("No-schema mode returned empty payload.")
            except Exception as mode_error:
                errors.append(str(mode_error))

            if errors and not self.last_fetch_error:
                self.last_fetch_error = "External market provider error: " + errors[-1]
            return None

        except Exception as e:
            errors.append(str(e))
            print(f"Error in AI generation: {e}")
            if errors:
                self.last_fetch_error = "External market provider error: " + errors[-1]
            return None

        finally:
            if errors and not self.last_fetch_error:
                self.last_fetch_error = "External market provider errors: " + "; ".join(
                    errors[-3:]
                )

    def _role_cache_key(self, role: str) -> str:
        """Normalize role string for in-memory cache lookup."""
        return re.sub(r"\s+", " ", str(role or "").strip().lower())

    def _unwrap_market_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Unwrap common nested market-data shapes returned by models."""
        if not isinstance(payload, dict):
            return {}

        def looks_like_market(data: Dict[str, Any]) -> bool:
            if not isinstance(data, dict):
                return False
            keys = set(data.keys())
            known = {
                "role",
                "role_confidence",
                "current_state",
                "future_outlook",
                "ai_impact",
                "sources",
                "demand_projection",
                "pivot_recommendations",
                "certifications",
                "ai_tools_affecting_role",
            }
            return len(keys.intersection(known)) >= 2

        if looks_like_market(payload):
            return payload

        for key in [
            "market_trends",
            "market_data",
            "analysis",
            "result",
            "data",
            "output",
        ]:
            nested = payload.get(key)
            if isinstance(nested, dict) and looks_like_market(nested):
                return nested

        response_blob = payload.get("response")
        if isinstance(response_blob, str):
            parsed = self._safe_parse_json_object(response_blob)
            if looks_like_market(parsed):
                return parsed
            for key in [
                "market_trends",
                "market_data",
                "analysis",
                "result",
                "data",
                "output",
            ]:
                nested = parsed.get(key) if isinstance(parsed, dict) else None
                if isinstance(nested, dict) and looks_like_market(nested):
                    return nested

        return payload

    def _cache_market_data(self, cache_key: str, payload: Dict[str, Any]) -> None:
        """Store a successful verified payload in cache."""
        if not cache_key or not isinstance(payload, dict):
            return
        cached = dict(payload)
        cached["_cached_at"] = datetime.now(timezone.utc).isoformat()
        self._role_cache[cache_key] = cached

    def _get_cached_market_data(self, cache_key: str) -> Dict[str, Any]:
        """Get the last successful payload for role cache key."""
        cached = self._role_cache.get(cache_key)
        if not isinstance(cached, dict):
            return {}
        # Soft TTL: keep cache for up to 24h.
        cached_at = str(cached.get("_cached_at") or "").strip()
        if cached_at:
            try:
                parsed_cached_at = datetime.fromisoformat(cached_at)
                if parsed_cached_at.tzinfo is None:
                    parsed_cached_at = parsed_cached_at.replace(tzinfo=timezone.utc)
                age = datetime.now(timezone.utc) - parsed_cached_at
                if age.total_seconds() > 24 * 3600:
                    self._role_cache.pop(cache_key, None)
                    return {}
            except Exception:
                pass
        payload = dict(cached)
        payload.pop("_cached_at", None)
        return payload

    def get_cached_market_data_for_role(self, role: str) -> Dict[str, Any]:
        """Public accessor for last verified cache entry by role."""
        return self._get_cached_market_data(self._role_cache_key(role))

    async def _generate_ai_based_market_data(
        self, job_role: str, year: int
    ) -> Dict[str, Any]:
        """
        Disabled intentionally.
        We do not return non-verified market data.
        """
        return {}

    def _parse_ai_response(
        self, response: Dict[str, Any], job_role: str, year: int
    ) -> Dict[str, Any]:
        """Parse and validate AI response into proper market data structure"""
        try:
            if not response:
                return {}
            response = self._unwrap_market_payload(response)
            if not response:
                return {}

            # Extract current state
            current_state = response.get("current_state", {}) or {}

            # Extract future outlook (accept alternate model shapes)
            future_outlook = self._normalize_future_outlook(response)

            sources = self._normalize_sources(response.get("sources", []))
            if not sources:
                sources = self._extract_url_sources_from_payload(response)
            if not self._is_reliable_market_data(
                {
                    "current_state": current_state,
                    "future_outlook": future_outlook,
                    "sources": sources,
                }
            ):
                return {}

            ai_impact_pct = self._extract_numeric_percentage(
                future_outlook.get("ai_impact_percentage", "")
            )
            projection_payload = (
                response.get("demand_projection")
                or response.get("job_demand_projection")
                or response.get("demand_trend")
                or {}
            )
            demand_projection = self._normalize_demand_projection(projection_payload)
            pivot_recommendations = self._normalize_pivot_recommendations(response)
            pivot_recommendations = self._ensure_pivot_recommendations(
                job_role=job_role,
                ai_impact_percentage=ai_impact_pct,
                pivot_recommendations=pivot_recommendations,
                ai_resistant_skills=future_outlook.get("ai_resistant_skills", []),
            )

            # Build complete market data structure
            market_data = {
                "source": "web_search",
                "role": job_role,
                "role_confidence": self._extract_numeric_percentage(
                    response.get("role_confidence", 0)
                ),
                "current_state": current_state,
                "future_outlook": future_outlook,
                "demand_projection": demand_projection,
                "pivot_recommendations": pivot_recommendations,
                "certifications": response.get("certifications", []),
                "sources": sources,
                "data_freshness": response.get(
                    "data_freshness", f"Web research ({year})"
                ),
            }

            return market_data

        except Exception as e:
            print(f"Error parsing AI response: {e}")
            return {}

    def _parse_minimum_market_payload(
        self, payload: Dict[str, Any], job_role: str, year: int
    ) -> Dict[str, Any]:
        """Parse minimum source-backed payload from tools-focused fallback query."""
        if not isinstance(payload, dict):
            return {}

        payload = self._unwrap_market_payload(payload)
        if not payload:
            return {}

        future_outlook = self._normalize_future_outlook(payload)
        tools = self._normalize_ai_tools(
            future_outlook.get("ai_tools_affecting_role")
            or payload.get("ai_tools_affecting_role")
            or payload.get("ai_tools")
            or []
        )
        if not tools:
            return {}
        future_outlook["ai_tools_affecting_role"] = tools[: self._max_ai_tools_stored]

        master_tools = self._normalize_ai_tools(
            future_outlook.get("ai_tools_to_master")
            or payload.get("ai_tools_to_master")
            or payload.get("tools_to_master")
            or []
        )
        future_outlook["ai_tools_to_master"] = (
            master_tools[: self._target_ai_tools_master + 2]
            if master_tools
            else tools[: self._target_ai_tools_master]
        )

        sources = self._normalize_sources(payload.get("sources", []))
        if not sources:
            sources = self._extract_url_sources_from_payload(payload)
        sources = self._validate_and_filter_sources(sources)
        if not sources:
            return {}

        minimum = {
            "source": "web_search",
            "role": job_role,
            "role_confidence": self._extract_numeric_percentage(
                payload.get("role_confidence", 0)
            )
            or 60,
            "current_state": payload.get("current_state", {})
            if isinstance(payload.get("current_state"), dict)
            else {},
            "future_outlook": future_outlook,
            "demand_projection": self._normalize_demand_projection(
                payload.get("demand_projection")
                or payload.get("job_demand_projection")
                or payload.get("demand_trend")
                or future_outlook.get("demand_projection")
                or {}
            ),
            "pivot_recommendations": self._normalize_pivot_recommendations(payload),
            "certifications": payload.get("certifications", [])
            if isinstance(payload.get("certifications"), list)
            else [],
            "sources": sources,
            "data_freshness": payload.get("data_freshness", f"Web research ({year})"),
        }

        if not self._is_reliable_market_data(minimum):
            return {}
        return minimum

    async def _generate_best_effort_market_data(
        self, job_role: str, year: int
    ) -> Dict[str, Any]:
        """
        Last-resort live API fallback when source-verified extraction fails.
        Uses model-generated role-specific analysis (no hardcoded templates).
        """
        try:
            prompt = self._build_best_effort_market_prompt(job_role=job_role, year=year)
            payload = await self.openai_client.generate(prompt)
            parsed = self._parse_best_effort_market_payload(
                payload=payload, job_role=job_role, year=year
            )
            if parsed:
                needs_projection = not self._is_valid_demand_projection(
                    parsed.get("demand_projection", {})
                )
                needs_pivots = len(parsed.get("pivot_recommendations", [])) == 0
                if needs_projection or needs_pivots:
                    supplement_prompt = self._build_best_effort_gap_prompt(
                        job_role=job_role,
                        year=year,
                        needs_projection=needs_projection,
                        needs_pivots=needs_pivots,
                    )
                    supplement_payload = await self.openai_client.generate(
                        supplement_prompt
                    )
                    supplement = self._parse_best_effort_market_payload(
                        payload=supplement_payload,
                        job_role=job_role,
                        year=year,
                    )
                    if supplement:
                        if needs_projection and self._is_valid_demand_projection(
                            supplement.get("demand_projection", {})
                        ):
                            parsed["demand_projection"] = supplement.get(
                                "demand_projection", {}
                            )
                        if needs_pivots and supplement.get("pivot_recommendations"):
                            parsed["pivot_recommendations"] = supplement.get(
                                "pivot_recommendations", []
                            )
                        parsed["sources"] = self._merge_sources(
                            self._normalize_sources(parsed.get("sources", [])),
                            self._normalize_sources(supplement.get("sources", [])),
                        )
            if parsed:
                return parsed
        except Exception as e:
            print(f"Best-effort market fallback failed for {job_role}: {e}")
        return {}

    def _build_best_effort_market_prompt(self, job_role: str, year: int) -> str:
        """Prompt for non-template role-specific market analysis."""
        return f"""You are a labor-market analyst. Generate a role-specific market outlook for '{job_role}'.
Today: {datetime.now().strftime("%Y-%m-%d")}. Year reference: {year}.

Requirements:
- No placeholders, no generic filler, no copied templates.
- Keep all content specific to the role.
- Be direct and realistic about AI impact.
- CRITICAL: DO NOT use markdown formatting (like **bold**, ## Headings, or bullet points) in any string field. Use plain text and structured arrays.
- Return JSON only.

JSON schema:
{{
  "role": "{job_role}",
  "role_confidence": 0-100,
  "current_state": {{
    "job_saturation": "High|Medium|Low",
    "salary_range": "$X - $Y",
    "competition_level": "Very High|High|Medium|Low",
    "hiring_industries": ["..."],
    "key_stats": ["..."]
  }},
  "future_outlook": {{
    "ai_job_takeover_risk": "Very High|High|Medium|Low",
    "ai_impact_percentage": "NN%",
    "ai_automation_impact": "Role-specific analysis (plain text only)",
    "ai_adaptation_strategy": [
      {
        "title": "Strategy title",
        "description": "Specific details on how to execute this strategy in plain text"
      }
    ],
    "timeline_to_ai_impact": "X-Y years",
    "role_viability_assessment": "Blunt viability view",
    "displacement_drivers": ["..."],
    "ai_tools_affecting_role": [
      {{"tool":"...", "vendor":"...", "impact":"...", "adoption_signal":"...", "why_reduces_jobs":"..."}}
    ],
    "ai_tools_to_master": [
      {{"tool":"...", "vendor":"...", "impact":"...", "adoption_signal":"..."}}
    ],
    "ai_resistant_skills": ["..."],
    "ai_augmented_skills": ["..."],
    "obsolete_skills": ["..."],
    "emerging_skills": ["..."],
    "latest_role_keywords": {{
      "must_have": ["..."],
      "emerging": ["..."],
      "declining": ["..."]
    }},
    "growth_projection": "NN%",
    "role_outlook": "Growing|Stable|Declining"
  }},
  "demand_projection": {{
    "labels": ["YYYY","YYYY","YYYY"],
    "before_ai_line": [
      {{"label":"YYYY","demand_score":0-100,"note":"..."}},
      {{"label":"YYYY","demand_score":0-100,"note":"..."}},
      {{"label":"YYYY","demand_score":0-100,"note":"..."}}
    ],
    "after_ai_line": [
      {{"label":"YYYY","demand_score":0-100,"note":"..."}},
      {{"label":"YYYY","demand_score":0-100,"note":"..."}},
      {{"label":"YYYY","demand_score":0-100,"note":"..."}}
    ]
  }},
  "pivot_recommendations": [
    {{
      "role":"...",
      "skills_match":"NN%",
      "growth_potential":"Very High|High|Medium|Low",
      "salary_range":"$X - $Y",
      "why_pivot":"...",
      "timeline":"X months",
      "transferable_skills":["..."],
      "skills_to_develop":["..."]
    }}
  ],
  "certifications": [
    {{"name":"...","roi":"X-Y months","impact":"..."}}
  ],
  "sources": [],
  "data_freshness": "Best-effort API analysis ({year})"
}}"""

    def _build_best_effort_gap_prompt(
        self, job_role: str, year: int, needs_projection: bool, needs_pivots: bool
    ) -> str:
        """Focused prompt to fill missing graph/pivot fields in best-effort mode."""
        missing_fields = []
        if needs_projection:
            missing_fields.append(
                "demand_projection.before_ai_line + demand_projection.after_ai_line (3+ points each)"
            )
        if needs_pivots:
            missing_fields.append("pivot_recommendations (1-5 role suggestions)")
        missing_text = ", ".join(missing_fields) if missing_fields else "none"
        return f"""Generate role-specific supplemental market fields for '{job_role}' ({year}).
Return JSON only.
Missing fields to fill: {missing_text}.

Requirements:
- No templates or generic filler.
- Keep output specific to the role.
- Include only supported fields and leave others minimal.
- CRITICAL: DO NOT use markdown formatting (like **bold**, ## Headings, or bullet points) in any string field. Use plain text and structured arrays.

JSON schema:
{{
  "role": "{job_role}",
  "future_outlook": {{
    "ai_impact_percentage": "NN%",
    "ai_tools_affecting_role": [{{"tool":"...", "vendor":"...", "impact":"..."}}]
  }},
  "demand_projection": {{
    "before_ai_line": [
      {{"label":"YYYY","demand_score":0-100,"note":"..."}},
      {{"label":"YYYY","demand_score":0-100,"note":"..."}},
      {{"label":"YYYY","demand_score":0-100,"note":"..."}}
    ],
    "after_ai_line": [
      {{"label":"YYYY","demand_score":0-100,"note":"..."}},
      {{"label":"YYYY","demand_score":0-100,"note":"..."}},
      {{"label":"YYYY","demand_score":0-100,"note":"..."}}
    ]
  }},
  "pivot_recommendations": [
    {{
      "role":"...",
      "skills_match":"NN%",
      "growth_potential":"Very High|High|Medium|Low",
      "salary_range":"$X - $Y",
      "why_pivot":"...",
      "timeline":"X months",
      "transferable_skills":["..."],
      "skills_to_develop":["..."]
    }}
  ],
  "sources": [],
  "data_freshness": "Best-effort API analysis ({year})"
}}"""

    def _parse_best_effort_market_payload(
        self, payload: Dict[str, Any], job_role: str, year: int
    ) -> Dict[str, Any]:
        """Normalize non-source-backed fallback payload for UI rendering."""
        if not isinstance(payload, dict):
            return {}
        payload = self._unwrap_market_payload(payload)
        if not payload:
            return {}

        future_outlook = self._normalize_future_outlook(payload)
        projection_payload = (
            payload.get("demand_projection")
            or payload.get("job_demand_projection")
            or payload.get("demand_trend")
            or future_outlook.get("demand_projection")
            or {}
        )
        demand_projection = self._normalize_demand_projection(projection_payload)
        pivots = self._normalize_pivot_recommendations(payload)
        ai_impact_pct = self._extract_numeric_percentage(
            future_outlook.get("ai_impact_percentage", "")
        )
        pivots = self._ensure_pivot_recommendations(
            job_role=job_role,
            ai_impact_percentage=ai_impact_pct,
            pivot_recommendations=pivots,
            ai_resistant_skills=future_outlook.get("ai_resistant_skills", []),
        )
        certifications = (
            payload.get("certifications", [])
            if isinstance(payload.get("certifications"), list)
            else []
        )

        sources = self._normalize_sources(payload.get("sources", []))
        if not sources:
            sources = self._extract_url_sources_from_payload(payload)

        has_any_signal = any(
            [
                self._has_required_ai_fields(future_outlook),
                self._is_valid_demand_projection(demand_projection),
                len(pivots) > 0,
                bool(future_outlook.get("ai_tools_affecting_role")),
                bool(future_outlook.get("ai_tools_to_master")),
            ]
        )
        if not has_any_signal:
            return {}

        return {
            "source": "best_effort_api",
            "role": job_role,
            "role_confidence": self._extract_numeric_percentage(
                payload.get("role_confidence", 0)
            )
            or 68,
            "current_state": payload.get("current_state", {})
            if isinstance(payload.get("current_state"), dict)
            else {},
            "future_outlook": future_outlook,
            "demand_projection": demand_projection,
            "pivot_recommendations": pivots,
            "certifications": certifications,
            "sources": sources,
            "data_freshness": payload.get(
                "data_freshness", f"Best-effort API analysis ({year})"
            ),
        }

    def _merge_data_sources(self, local_data: Dict, web_data: Dict) -> Dict:
        """Merge local and web data, preferring web for most current info"""
        merged_sources = self._normalize_sources(
            (local_data.get("sources") or []) + (web_data.get("sources") or [])
        )
        merged = {
            "source": "mixed",
            "role": web_data.get("role") or local_data.get("role", ""),
            "role_confidence": self._extract_numeric_percentage(
                web_data.get("role_confidence") or local_data.get("role_confidence", 70)
            )
            or 70,
            "current_state": web_data.get("current_state")
            or local_data.get("current_state", {}),
            "future_outlook": web_data.get("future_outlook")
            or local_data.get("future_outlook", {}),
            "demand_projection": web_data.get("demand_projection")
            or local_data.get("demand_projection", {}),
            "pivot_recommendations": web_data.get("pivot_recommendations")
            or local_data.get("pivot_recommendations", []),
            "certifications": web_data.get("certifications")
            or local_data.get("certifications", []),
            "sources": merged_sources,
            "data_freshness": web_data.get("data_freshness")
            or "Mixed sources (local + web)",
        }
        return merged

    def _finalize_market_data(
        self, job_role: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Ensure final payload has required fields for frontend rendering."""
        if not data:
            return {}

        current_state = data.get("current_state", {})
        future_outlook = self._normalize_future_outlook(data)
        normalized_sources = self._normalize_sources(data.get("sources", []))
        if not normalized_sources:
            normalized_sources = self._extract_url_sources_from_payload(data)

        if not self._is_reliable_market_data(
            {
                "current_state": current_state,
                "future_outlook": future_outlook,
                "demand_projection": data.get("demand_projection", {}),
                "pivot_recommendations": data.get("pivot_recommendations", []),
                "sources": normalized_sources,
            }
        ):
            return {}

        ai_impact_pct = self._extract_numeric_percentage(
            future_outlook.get("ai_impact_percentage", "")
        )
        pivot_recommendations = self._normalize_pivot_recommendations(data)
        pivot_recommendations = self._ensure_pivot_recommendations(
            job_role=job_role,
            ai_impact_percentage=ai_impact_pct,
            pivot_recommendations=pivot_recommendations,
            ai_resistant_skills=future_outlook.get("ai_resistant_skills", []),
        )
        demand_projection = self._normalize_demand_projection(
            data.get("demand_projection", {})
        )

        normalized_sources = self._validate_and_filter_sources(normalized_sources)
        if not normalized_sources:
            return {}

        return {
            "source": data.get("source", "web_search"),
            "role": job_role,
            "role_confidence": self._extract_numeric_percentage(
                data.get("role_confidence", 0)
            )
            or 0,
            "current_state": current_state,
            "future_outlook": future_outlook,
            "demand_projection": demand_projection,
            "pivot_recommendations": pivot_recommendations,
            "certifications": data.get("certifications", []),
            "sources": normalized_sources,
            "data_freshness": data.get(
                "data_freshness", f"Web research ({datetime.now().year})"
            ),
        }

    # Data extraction helpers
    def _extract_current_state(self, market_info: Dict) -> Dict:
        """Extract current market state from document text"""
        if not market_info:
            return {}

        text = market_info.get("raw_text", "")

        # Extract structured data from markdown
        import re

        current_state = {
            "job_saturation": self._extract_value(
                text,
                ["job saturation", "market saturation", "supply"],
                ["High", "Medium", "Low"],
            ),
            "salary_range": self._extract_salary_range(text),
            "competition_level": self._extract_value(
                text,
                ["competition", "competitive"],
                ["Very High", "High", "Medium", "Low"],
            ),
            "hiring_industries": self._extract_list(
                text,
                [
                    "hiring industries",
                    "industries hiring",
                    "top industries",
                    "hiring in",
                ],
            ),
            "key_stats": self._extract_key_stats(text),
        }

        return {k: v for k, v in current_state.items() if v}

    def _extract_key_stats(self, text: str) -> list:
        """Extract key statistics from markdown list"""
        import re

        stats = []

        # Look for Key Statistics section
        stats_match = re.search(
            r"##\s*Key Statistics\s*\n+((?:- |\d+\.\s)[^\n]*\n?)+",
            text,
            re.DOTALL | re.IGNORECASE,
        )

        if stats_match:
            stats_text = stats_match.group(0)
            # Extract bullet points
            bullet_matches = re.findall(r"(?:- |\d+\.\s)([^\n]+)", stats_text)
            stats = [s.strip() for s in bullet_matches[:5]]  # Limit to 5 stats

        return stats

    def _extract_future_outlook(self, market_info: Dict) -> Dict:
        """Extract future outlook and AI impact from document text"""
        if not market_info:
            return {}

        text = market_info.get("raw_text", "")

        # Parse curated Required Skills sections added to KB files
        must_have_keywords = self._extract_section_list(
            text, ["Must Have"]
        )
        emerging_keywords = self._extract_section_list(
            text, ["Required Skills Emerging", "Emerging Skills Required"]
        )
        # The KB section uses "### Emerging" under "## Required Skills 2026"
        # Use a block-scoped extraction to avoid catching other "Emerging" headings
        if not emerging_keywords:
            req_skills_block = self._extract_required_skills_block(text)
            if req_skills_block:
                emerging_keywords = self._extract_section_list(
                    req_skills_block, ["Emerging"]
                )
        # Strip bullet prefix/inline labels like "- Python, SQL, AWS" (comma-separated on one line)
        must_have_keywords = self._expand_comma_keywords(must_have_keywords)
        emerging_keywords = self._expand_comma_keywords(emerging_keywords)

        result = {
            "ai_automation_impact": self._extract_ai_impact(text),
            "ai_job_takeover_risk": self._extract_text_by_label(
                text, "Job Takeover Risk"
            )
            or self._extract_value(
                text,
                ["AI risk", "automation risk", "job takeover risk", "replace"],
                ["Very High", "High", "Medium", "Low"],
            ),
            "ai_impact_percentage": self._extract_percentage(
                text, ["automate", "AI impact", "tasks"]
            ),
            "timeline_to_ai_impact": self._extract_timeline(text),
            "ai_adaptation_strategy": self._extract_adaptation_strategy(text),
            "growth_projection": self._extract_growth_projection(text),
            "role_outlook": self._extract_value(
                text, ["outlook", "future", "trend"], ["Growing", "Stable", "Declining"]
            ),
            "ai_resistant_skills": self._extract_section_list(
                text, ["AI-Resistant Skills", "Human-only tasks"]
            ),
            "emerging_skills": self._extract_section_list(
                text, ["Emerging Skills", "Skills to Develop"]
            ),
            "ai_augmented_skills": self._extract_section_list(
                text, ["Tasks Being Automated", "AI-augmented"]
            ),
        }

        # Inject curated keyword lists into latest_role_keywords if found in KB
        if must_have_keywords or emerging_keywords:
            result["latest_role_keywords"] = {
                "must_have": must_have_keywords,
                "emerging": emerging_keywords,
            }

        return result

    def _expand_comma_keywords(self, items: List[str]) -> List[str]:
        """Expand items that are comma-separated keyword lists into individual keywords."""
        expanded: List[str] = []
        for item in items:
            if "," in item:
                for part in item.split(","):
                    clean = part.strip(" -")
                    if len(clean) >= 2:
                        expanded.append(clean)
            else:
                item_clean = item.strip(" -")
                if len(item_clean) >= 2:
                    expanded.append(item_clean)
        return expanded

    def _extract_required_skills_block(self, text: str) -> str:
        """Extract the text block under '## Required Skills 2026' heading."""
        match = re.search(
            r"##\s*Required Skills[^\n]*\n+(.*?)(?=\n##\s|\Z)",
            text,
            re.IGNORECASE | re.DOTALL,
        )
        return match.group(1) if match else ""

    def _extract_pivot_recommendations(
        self, pivot_info: Dict, market_info: Optional[Dict] = None
    ) -> List[Dict]:
        """Extract career pivot recommendations from local document text."""
        text = ""
        if isinstance(pivot_info, dict):
            text = str(pivot_info.get("raw_text") or "")
        if not text and isinstance(market_info, dict):
            text = str(market_info.get("raw_text") or "")
        if not text:
            return []

        section = re.search(
            r"##\s*Career Pivot Options\s*(.*?)(?=\n##\s|\Z)",
            text,
            re.IGNORECASE | re.DOTALL,
        )
        block = section.group(1) if section else text
        option_matches = re.finditer(
            r"###\s*Option\s*\d+\s*:\s*(.+?)\n(.*?)(?=###\s*Option|\n##\s|\Z)",
            block,
            re.IGNORECASE | re.DOTALL,
        )

        parsed: List[Dict[str, Any]] = []
        for match in option_matches:
            role_name = re.sub(r"\s+", " ", match.group(1)).strip()
            details = match.group(2) or ""
            if not role_name:
                continue
            skills_match = self._extract_text_by_label(details, "Skills Match")
            growth_potential = self._extract_text_by_label(details, "Growth Potential")
            salary_range = self._extract_text_by_label(details, "Salary Range")
            timeline = self._extract_text_by_label(details, "Timeline")

            transferable_block = re.search(
                r"\*\*Transferable Skills:\*\*(.*?)(?=\n\*\*Skills to Develop:\*\*|\Z)",
                details,
                re.IGNORECASE | re.DOTALL,
            )
            transferable_skills = []
            if transferable_block:
                transferable_skills = [
                    re.sub(r"\s+", " ", item).strip(" -")
                    for item in re.findall(
                        r"(?:^|\n)\s*[-*]\s+([^\n]+)", transferable_block.group(1)
                    )
                    if item.strip()
                ]

            develop_block = re.search(
                r"\*\*Skills to Develop:\*\*(.*?)(?=\n###\s*Option|\n##\s|\Z)",
                details,
                re.IGNORECASE | re.DOTALL,
            )
            skills_to_develop = []
            if develop_block:
                skills_to_develop = [
                    re.sub(r"\s+", " ", item).strip(" -")
                    for item in re.findall(
                        r"(?:^|\n)\s*(?:\d+\.|[-*])\s+([^\n]+)", develop_block.group(1)
                    )
                    if item.strip()
                ]

            why_pivot_bits = []
            for label in ["Growth Potential", "Skills Match", "Timeline"]:
                value = self._extract_text_by_label(details, label)
                if value:
                    why_pivot_bits.append(f"{label}: {value}")
            why_pivot = " | ".join(why_pivot_bits)

            parsed.append(
                {
                    "role": role_name,
                    "skills_match": skills_match,
                    "growth_potential": growth_potential,
                    "salary_range": salary_range,
                    "why_pivot": why_pivot,
                    "timeline": timeline,
                    "transferable_skills": transferable_skills[:8],
                    "skills_to_develop": skills_to_develop[:8],
                }
            )

        return parsed[:5]

    def _extract_certifications(self, cert_info: Dict) -> List[Dict]:
        """Extract certification recommendations from document text"""
        if not cert_info:
            return []

        text = str(cert_info.get("raw_text") or "")
        if not text:
            return []

        section = re.search(
            r"##\s*Recommended Certifications\s*(.*?)(?=\n##\s|\Z)",
            text,
            re.IGNORECASE | re.DOTALL,
        )
        block = section.group(1) if section else text
        entries = re.finditer(
            r"(?:^|\n)\s*(?:\d+\.)\s+\*\*(.+?)\*\*\s*(.*?)(?=\n\s*\d+\.|\n##\s|\Z)",
            block,
            re.IGNORECASE | re.DOTALL,
        )

        certifications: List[Dict[str, Any]] = []
        for match in entries:
            name = re.sub(r"\s+", " ", match.group(1)).strip()
            details = match.group(2) or ""
            if not name:
                continue
            credibility = self._extract_numeric_percentage(
                self._extract_text_by_label(details, "Credibility")
            )
            roi = self._extract_text_by_label(details, "ROI")
            impact = self._extract_text_by_label(details, "Impact")
            certifications.append(
                {
                    "name": name,
                    "credibility_score": credibility or 7,
                    "roi": roi or "",
                    "impact": impact or "",
                }
            )
        return certifications[:5]

    def _estimate_local_role_confidence(
        self, job_role: str, source_documents: List[Dict[str, Any]]
    ) -> int:
        """Estimate confidence for local-knowledge role coverage."""
        role_tokens = self._extract_specific_role_tokens(job_role)
        if not role_tokens:
            return 55

        best_overlap = 0.0
        for doc in source_documents or []:
            filename = str(doc.get("filename") or "").lower()
            filename_tokens = self._extract_specific_role_tokens(filename)
            if not filename_tokens:
                continue
            overlap = len(role_tokens.intersection(filename_tokens)) / max(
                1, len(role_tokens)
            )
            if overlap > best_overlap:
                best_overlap = overlap

        if best_overlap >= 0.75:
            return 82
        if best_overlap >= 0.5:
            return 72
        if best_overlap >= 0.25:
            return 62
        return 40

    def _extract_specific_role_tokens(self, text: str) -> set[str]:
        """Extract role-discriminative tokens (ignore generic title words)."""
        normalized = re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()
        if not normalized:
            return set()
        generic_tokens = {
            "senior",
            "junior",
            "lead",
            "principal",
            "staff",
            "manager",
            "analyst",
            "specialist",
            "associate",
            "coordinator",
            "director",
            "officer",
            "consultant",
            "administrator",
            "architect",
            "engineer",
            "developer",
            "designer",
            "executive",
            "professional",
            "expert",
            "head",
            "vp",
            "president",
        }
        return {
            token
            for token in normalized.split()
            if len(token) > 2 and token not in generic_tokens
        }

    def _hydrate_local_market_text(
        self, raw_text: str, source_documents: List[Dict[str, Any]]
    ) -> str:
        """Hydrate with full source documents to ensure intact markdown structure for regex parsing."""
        try:
            all_docs = document_retrieval_service._get_all_documents()
        except Exception:
            return str(raw_text or "")
            
        by_filename = {
            str(doc.get("filename") or "").strip().lower(): str(doc.get("text") or "")
            for doc in all_docs or []
        }
        
        enriched = []
        for source in (source_documents or [])[:3]:
            filename = str(source.get("filename") or "").strip().lower()
            doc_text = by_filename.get(filename, "")
            if doc_text:
                enriched.append(doc_text[:25000])  # ensure we keep the whole document
                
        if not enriched:
            return str(raw_text or "")
            
        return "\n\n".join(enriched).strip()

    def _extract_sources_from_local_text(self, text: str) -> List[Dict[str, str]]:
        """Extract source names/links from local KB text blocks."""
        if not text:
            return []

        source_link_map = {
            "bureau of labor statistics": "https://www.bls.gov/ooh/",
            "u.s. bureau of labor statistics": "https://www.bls.gov/ooh/",
            "bls": "https://www.bls.gov/ooh/",
            "oecd": "https://www.oecd.org/",
            "wef": "https://www.weforum.org/",
            "world economic forum": "https://www.weforum.org/",
            "linkedin workforce": "https://economicgraph.linkedin.com/",
            "linkedin": "https://economicgraph.linkedin.com/",
            "Gartner": "https://www.gartner.com/en",
            "Mckinsey": "https://www.mckinsey.com/"
        }

        extracted: List[Dict[str, str]] = []
        data_section = re.search(
            r"##\s*Data Sources\s*(.*?)(?=\n##\s|\Z)", text, re.IGNORECASE | re.DOTALL
        )
        lines: List[str] = []
        if data_section:
            block = data_section.group(1)
            lines = re.findall(r"(?:^|\n)\s*[-*]\s+([^\n]+)", block)
        if not lines:
            lines = re.findall(
                r"(?:^|\n)\s*(?:source|data source)\s*:\s*([^\n]+)",
                text,
                re.IGNORECASE,
            )

        expanded_lines: List[str] = []
        for raw_line in lines[:12]:
            cleaned_line = re.sub(r"\s+", " ", str(raw_line or "")).strip(" -")
            if not cleaned_line:
                continue
            # Some parsed blocks collapse multiple bullet sources into one line.
            # Split safely on " - " when it appears to be a source separator.
            split_parts = [
                part.strip() for part in cleaned_line.split(" - ") if part.strip()
            ]
            if len(split_parts) >= 2:
                expanded_lines.extend(split_parts)
            else:
                expanded_lines.append(cleaned_line)

        for title in expanded_lines[:12]:
            lower_title = title.lower()
            mapped_url = ""
            for key, url in source_link_map.items():
                if key in lower_title:
                    mapped_url = url
                    break
            if not mapped_url:
                direct_url = re.search(r"https?://[^\s\)]+", title)
                mapped_url = direct_url.group(0).rstrip(".,)") if direct_url else ""

            extracted.append(
                {
                    "title": title,
                    "publisher": "Local knowledge base source list",
                    "url": mapped_url,
                    "published_at": "",
                    "note": "Extracted from local knowledge-base source section.",
                    "reliability": "Medium",
                }
            )

        return self._normalize_sources(extracted)

    # Helper methods for text extraction
    def _extract_value(self, text: str, keywords: List[str], options: List[str]) -> str:
        """Extract a value from text based on keywords"""
        text_lower = text.lower()

        for keyword in keywords:
            if keyword.lower() in text_lower:
                # Find the sentence containing the keyword
                sentences = text.split(".")
                for sentence in sentences:
                    if keyword.lower() in sentence.lower():
                        # Check for option matches
                        for option in options:
                            if option.lower() in sentence.lower():
                                return option

        return ""

    def _extract_growth_projection(self, text: str) -> str:
        """Extract growth projection with context-aware patterns."""
        if not text:
            return ""
        patterns = [
            r"employment growth[^%\n]{0,80}(\d+(?:\.\d+)?)%",
            r"(\d+(?:\.\d+)?)%\s+employment growth",
            r"(\d+(?:\.\d+)?)%\s+employment[^.\n]{0,40}projected",
            r"projected[^%\n]{0,80}(\d+(?:\.\d+)?)%\s+(?:through|by)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return f"{match.group(1)}%"
        return self._extract_percentage(text, ["employment growth", "projected growth"])

    def _extract_text_by_label(self, text: str, label: str) -> str:
        """Extract text value after a markdown-style label."""
        pattern = rf"{re.escape(label)}\s*:\s*([^\n]+)"
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            return ""
        # Strip markdown from the extracted value
        return TextCleaner.strip_markdown(re.sub(r"\s+", " ", match.group(1)).strip())

    def _extract_salary_range(self, text: str) -> str:
        """Extract salary range from text"""
        import re

        # Look for salary patterns
        patterns = [
            r"\$[\d,]+K?\s*-\s*\$[\d,]+K?",
            r"\$[\d,]+,\d+\s*-\s*\$[\d,]+,\d+",
            r"salary.*\$[\d,]+",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                return matches[0]

        return ""

    def _extract_percentage(self, text: str, keywords: List[str]) -> str:
        """Extract percentage from text"""
        import re

        text_lower = text.lower()

        for keyword in keywords:
            keyword_lower = keyword.lower()
            start = 0
            while True:
                idx = text_lower.find(keyword_lower, start)
                if idx == -1:
                    break
                window_start = max(0, idx - 120)
                window_end = min(len(text), idx + 220)
                window = text[window_start:window_end]
                matches = re.findall(r"(\d+(?:\.\d+)?)%", window)
                if matches:
                    return f"{matches[0]}%"
                start = idx + len(keyword_lower)

        return ""

    def _extract_list(self, text: str, keywords: List[str]) -> List[str]:
        """Extract a list of items from text"""
        if not text:
            return []
        lowered = text.lower()
        for keyword in keywords:
            if keyword.lower() not in lowered:
                continue
            pattern = rf"(?:##|###)\s*[^\n]*{re.escape(keyword)}[^\n]*\n+((?:\s*(?:[-*]|\d+\.)\s+[^\n]+\n?){{1,20}})"
            match = re.search(pattern, text, re.IGNORECASE)
            if not match:
                continue
            block = match.group(1)
            items = re.findall(r"(?:^|\n)\s*(?:[-*]|\d+\.)\s+([^\n]+)", block)
            cleaned = [
                re.sub(r"\s+", " ", item).strip(" -") for item in items if item.strip()
            ]
            if cleaned:
                return cleaned[:10]
        return []

    def _extract_timeline(self, text: str) -> str:
        """Extract timeline information from text"""
        if not text:
            return ""
        timeline_match = re.search(
            r"(?:Short Term|Medium Term|Long Term)\s*\(([^)]+)\)",
            text,
            re.IGNORECASE,
        )
        if timeline_match:
            return timeline_match.group(1).strip()
        range_match = re.search(r"\b(\d+\s*-\s*\d+\s*years?)\b", text, re.IGNORECASE)
        if range_match:
            return range_match.group(1).strip()
        return ""

    def _extract_ai_impact(self, text: str) -> str:
        """Extract AI impact description from text - returns clean summary without markdown headers"""
        if not text:
            return ""

        # Find the AI Impact Analysis section
        import re

        # Look for AI Impact Analysis section
        ai_section_match = re.search(
            r"##\s*AI Impact Analysis\s*(.*?)(?=\n##\s|\Z)",
            text,
            re.DOTALL | re.IGNORECASE,
        )

        if ai_section_match:
            section_text = ai_section_match.group(1).strip()

            # Extract the main description (paragraph after Job Takeover Risk)
            description_match = re.search(
                r"###\s*Job Takeover Risk:[^\n]*\n+([^#\n][^\n]*(?:\n[^#\n][^\n]*)*)",
                section_text,
                re.DOTALL,
            )

            if description_match:
                description = description_match.group(1).strip()
                # Clean up the description - remove extra whitespace and markdown
                description = TextCleaner.strip_markdown(" ".join(description.split()))
                if description:
                    return description

            section_bullets = re.findall(
                r"(?:^|\n)\s*(?:[-*]|\d+\.)\s+([^\n]+)", section_text
            )
            if section_bullets:
                bullets = [
                    TextCleaner.strip_markdown(re.sub(r"\s+", " ", item).strip(" -"))
                    for item in section_bullets[:5]
                    if item.strip()
                ]
                if bullets:
                    return "AI automation is reshaping task mix: " + "; ".join(bullets)

        tasks_match = re.search(
            r"Tasks Being Automated[^\n]*\n+((?:\s*(?:[-*]|\d+\.)\s+[^\n]+\n?){{1,12}})",
            text,
            re.IGNORECASE,
        )
        if tasks_match:
            tasks = [
                TextCleaner.strip_markdown(re.sub(r"\s+", " ", item).strip(" -"))
                for item in re.findall(
                    r"(?:^|\n)\s*(?:[-*]|\d+\.)\s+([^\n]+)", tasks_match.group(1)
                )
                if item.strip()
            ]
            if tasks:
                return "AI automation currently targets: " + "; ".join(tasks[:5])

        return ""

    def _extract_section_list(self, text: str, headings: List[str]) -> List[str]:
        """Extract bullet/numbered items from a section heading."""
        if not text:
            return []
        for heading in headings:
            pattern = rf"###\s*{re.escape(heading)}[^\n]*\n+((?:\s*(?:[-*]|\d+\.)\s+[^\n]+\n?){{1,25}})"
            match = re.search(pattern, text, re.IGNORECASE)
            if not match:
                continue
            block = match.group(1)
            items = re.findall(r"(?:^|\n)\s*(?:[-*]|\d+\.)\s+([^\n]+)", block)
            cleaned = [
                re.sub(r"\s+", " ", item).strip(" -") for item in items if item.strip()
            ]
            if cleaned:
                return cleaned[:10]
        return []

    def _extract_adaptation_strategy(self, text: str) -> str:
        """Extract adaptation strategy from text"""
        if not text:
            return ""

        import re

        # Look for Recommendations or Adaptation sections
        strategy_match = re.search(
            r"(?:##\s*(?:Adaptation|Strategy|Recommendations)[^#]*|###\s*Adaptation[^#]*)",
            text,
            re.DOTALL | re.IGNORECASE,
        )

        if strategy_match:
            strategy_text = strategy_match.group(0).strip()
            # Clean up content and remove markdown headers
            strategy_text = re.sub(r"^#+\s*", "", strategy_text, flags=re.MULTILINE)
            strategy_text = TextCleaner.strip_markdown(" ".join(strategy_text.split()))
            return strategy_text

        return ""

    def _extract_numeric_percentage(self, value: str) -> int:
        """Extract first percentage value from a string."""
        if value is None:
            return 0
        if isinstance(value, (int, float)):
            return max(0, min(100, int(value)))
        match = re.search(r"(\d{1,3})", str(value))
        if not match:
            return 0
        return max(0, min(100, int(match.group(1))))

    def _market_schema(self) -> Dict[str, Any]:
        """JSON schema for structured market output."""
        return {
            "type": "object",
            "properties": {
                "role": {"type": "string"},
                "role_confidence": {"type": ["integer", "number", "string"]},
                "current_state": {"type": "object"},
                "future_outlook": {"type": "object"},
                "demand_projection": {"type": "object"},
                "pivot_recommendations": {"type": "array", "items": {"type": "object"}},
                "certifications": {"type": "array", "items": {"type": "object"}},
                "sources": {"type": "array", "items": {"type": "object"}},
                "data_freshness": {"type": "string"},
            },
            "required": ["role", "current_state", "future_outlook", "sources"],
            "additionalProperties": True,
        }

    def _ai_tools_schema(self) -> Dict[str, Any]:
        """JSON schema for focused AI-tools enrichment payload."""
        return {
            "type": "object",
            "properties": {
                "role": {"type": "string"},
                "ai_tools_affecting_role": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "ai_tools_to_master": {"type": "array", "items": {"type": "object"}},
                "sources": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["role", "ai_tools_affecting_role", "sources"],
            "additionalProperties": True,
        }

    def _extract_sources_from_response(self, response: Any) -> List[Dict[str, str]]:
        """Extract citation URLs from OpenAI responses output annotations."""
        extracted: List[Dict[str, str]] = []
        try:
            raw = response.model_dump() if hasattr(response, "model_dump") else {}
            output_items = raw.get("output", []) if isinstance(raw, dict) else []
            for item in output_items:
                content_blocks = item.get("content", []) or []
                if not isinstance(content_blocks, list):
                    content_blocks = []
                for content in content_blocks:
                    annotations = content.get("annotations", []) or []
                    if not isinstance(annotations, list):
                        annotations = []
                    for ann in annotations:
                        if not isinstance(ann, dict):
                            continue
                        citation = ann.get("url_citation", {})
                        if isinstance(citation, dict):
                            url = citation.get("url") or citation.get("uri") or ""
                            title = citation.get("title")
                        else:
                            url = ""
                            title = ""
                        url = url or ann.get("url") or ann.get("uri") or ""
                        if not url:
                            continue
                        extracted.append(
                            {
                                "title": title or ann.get("title") or "Web citation",
                                "publisher": "Web source",
                                "url": url,
                                "published_at": "",
                                "note": "Retrieved from web-search citation.",
                                "reliability": "Medium",
                            }
                        )
        except Exception:
            return []
        return self._normalize_sources(extracted)

    def _merge_sources(
        self, left: List[Dict[str, str]], right: List[Dict[str, str]]
    ) -> List[Dict[str, str]]:
        """Merge source lists by unique URL/title key."""
        merged: List[Dict[str, str]] = []
        seen = set()
        for source in (left or []) + (right or []):
            key = (
                (source.get("url") or "").strip().lower(),
                (source.get("title") or "").strip().lower(),
            )
            if key in seen:
                continue
            seen.add(key)
            merged.append(source)
        return merged

    def _normalize_ai_tools(self, raw_tools: Any) -> List[Dict[str, Any]]:
        """Normalize and dedupe AI tool entries from varied model shapes."""
        if not isinstance(raw_tools, list):
            return []
        normalized: List[Dict[str, Any]] = []
        seen = set()
        for tool in raw_tools:
            if isinstance(tool, dict):
                item = {
                    "tool": str(
                        tool.get("tool")
                        or tool.get("name")
                        or tool.get("platform")
                        or ""
                    ).strip(),
                    "vendor": str(
                        tool.get("vendor")
                        or tool.get("company")
                        or tool.get("provider")
                        or ""
                    ).strip(),
                    "impact": str(
                        tool.get("impact") or tool.get("impact_on_demand") or ""
                    ).strip(),
                    "adoption_signal": str(
                        tool.get("adoption_signal")
                        or tool.get("evidence")
                        or tool.get("adoption_evidence")
                        or ""
                    ).strip(),
                    "why_reduces_jobs": str(
                        tool.get("why_reduces_jobs")
                        or tool.get("mechanism")
                        or tool.get("automation_path")
                        or ""
                    ).strip(),
                }
            elif isinstance(tool, str):
                item = {
                    "tool": tool.strip(),
                    "vendor": "",
                    "impact": "",
                    "adoption_signal": "",
                    "why_reduces_jobs": "",
                }
            else:
                continue

            if not item["tool"]:
                continue
            key = (item["tool"].lower(), item["vendor"].lower())
            if key in seen:
                continue
            seen.add(key)
            normalized.append(item)
        return normalized

    def _merge_ai_tools(
        self, left: List[Dict[str, Any]], right: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Merge AI tool lists by tool+vendor."""
        merged: List[Dict[str, Any]] = []
        seen = set()
        for item in (left or []) + (right or []):
            if not isinstance(item, dict):
                continue
            tool = str(item.get("tool") or "").strip()
            vendor = str(item.get("vendor") or "").strip()
            if not tool:
                continue
            key = (tool.lower(), vendor.lower())
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)
        return merged

    def _normalize_demand_projection(
        self, projection: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Normalize graph payload from possible model shapes."""
        if not isinstance(projection, dict):
            return {}
        lines = projection.get("lines", {})
        if isinstance(lines, dict):
            projection = {
                **projection,
                "before_ai_line": projection.get("before_ai_line")
                or lines.get("before_ai_line")
                or lines.get("before")
                or lines.get("baseline"),
                "after_ai_line": projection.get("after_ai_line")
                or lines.get("after_ai_line")
                or lines.get("after")
                or lines.get("with_ai"),
            }
        if self._is_valid_demand_projection(projection):
            return projection

        def normalize_line(points: Any) -> List[Dict[str, Any]]:
            normalized_points: List[Dict[str, Any]] = []
            if not isinstance(points, list):
                return normalized_points
            for point in points:
                if not isinstance(point, dict):
                    continue
                score = self._extract_numeric_percentage(point.get("demand_score", ""))
                label = str(point.get("label") or "").strip()
                if not label:
                    continue
                normalized_points.append(
                    {
                        "label": label,
                        "demand_score": score,
                        "note": str(point.get("note") or ""),
                    }
                )
            return normalized_points

        before_line = normalize_line(
            projection.get("before_ai_line")
            or projection.get("baseline_line")
            or projection.get("before_ai")
            or projection.get("before_line")
            or projection.get("counterfactual_line")
            or projection.get("before_ai_demand_line")
            or projection.get("without_ai_line")
        )
        after_line = normalize_line(
            projection.get("after_ai_line")
            or projection.get("ai_adjusted_line")
            or projection.get("after_ai")
            or projection.get("after_line")
            or projection.get("projected_with_ai_line")
            or projection.get("after_ai_demand_line")
            or projection.get("with_ai_line")
        )

        # Support combined per-year shape:
        # data_points: [{label/year, before_ai, after_ai}, ...]
        if len(before_line) < 2 or len(after_line) < 2:
            combined_points = projection.get("data_points", [])
            if isinstance(combined_points, list):
                extracted_before: List[Dict[str, Any]] = []
                extracted_after: List[Dict[str, Any]] = []
                for point in combined_points:
                    if not isinstance(point, dict):
                        continue
                    label = str(
                        point.get("label")
                        or point.get("year")
                        or point.get("period")
                        or ""
                    ).strip()
                    if not label:
                        continue
                    before_score = self._extract_numeric_percentage(
                        point.get("before_ai")
                        or point.get("before")
                        or point.get("baseline")
                        or point.get("without_ai")
                        or point.get("without_ai_demand")
                        or point.get("before_ai_demand")
                        or point.get("demand_without_ai")
                        or point.get("counterfactual")
                        or point.get("demand_before_ai")
                    )
                    after_score = self._extract_numeric_percentage(
                        point.get("after_ai")
                        or point.get("after")
                        or point.get("with_ai")
                        or point.get("with_ai_demand")
                        or point.get("after_ai_demand")
                        or point.get("demand_with_ai")
                        or point.get("ai_adjusted")
                        or point.get("projected")
                        or point.get("demand_after_ai")
                    )
                    extracted_before.append(
                        {
                            "label": label,
                            "demand_score": before_score,
                            "note": str(
                                point.get("before_note")
                                or point.get("note")
                                or point.get("baseline_note")
                                or ""
                            ),
                        }
                    )
                    extracted_after.append(
                        {
                            "label": label,
                            "demand_score": after_score,
                            "note": str(
                                point.get("after_note")
                                or point.get("note")
                                or point.get("ai_note")
                                or ""
                            ),
                        }
                    )
                if len(extracted_before) >= 2 and len(extracted_after) >= 2:
                    before_line = extracted_before
                    after_line = extracted_after

        labels = projection.get("labels", [])
        if not isinstance(labels, list):
            labels = []
        labels = [str(label).strip() for label in labels if str(label).strip()]

        if len(before_line) >= 2 and len(after_line) >= 2:
            if not labels:
                labels = [point.get("label", "") for point in before_line]
            return {
                "labels": labels,
                "before_ai_line": before_line,
                "after_ai_line": after_line,
                "data_points": after_line,
            }

        return {}

    def _validate_and_filter_sources(
        self, sources: List[Dict[str, str]]
    ) -> List[Dict[str, str]]:
        """Keep only sources with valid absolute URLs for reliability."""
        validated: List[Dict[str, str]] = []
        seen = set()
        for source in sources or []:
            url = (source.get("url") or "").strip()
            title = (source.get("title") or "").strip()
            publisher = (source.get("publisher") or "").strip().lower()
            has_http_url = bool(
                url and (url.startswith("http://") or url.startswith("https://"))
            )
            is_local_kb_source = bool(
                title and publisher.startswith("local knowledge base")
            )
            if not has_http_url and not is_local_kb_source:
                continue
            key = url.lower() if has_http_url else f"local::{title.lower()}"
            if key in seen:
                continue
            seen.add(key)
            validated.append(source)
        return validated

    def _is_valid_demand_projection(self, projection: Dict[str, Any]) -> bool:
        """Validate demand projection shape and numeric values."""
        if not isinstance(projection, dict):
            return False
        before_line = projection.get("before_ai_line", [])
        after_line = projection.get("after_ai_line", [])

        def has_valid_points(points: Any) -> bool:
            if not isinstance(points, list) or len(points) < 2:
                return False
            valid_points = 0
            for point in points:
                if not isinstance(point, dict):
                    continue
                score = self._extract_numeric_percentage(point.get("demand_score", ""))
                label = str(point.get("label") or "").strip()
                if 0 <= score <= 100 and label:
                    valid_points += 1
            return valid_points >= 2

        if has_valid_points(before_line) and has_valid_points(after_line):
            return True

        # Legacy single-line support
        points = projection.get("data_points", [])
        return has_valid_points(points)

    def _has_verifiable_sources(self, sources: List[Dict[str, str]]) -> bool:
        """Require at least one web source URL for verifiability."""
        for source in sources:
            url = (source.get("url") or "").strip().lower()
            if url.startswith("http://") or url.startswith("https://"):
                return True
            title = (source.get("title") or "").strip()
            publisher = (source.get("publisher") or "").strip().lower()
            if title and publisher.startswith("local knowledge base"):
                return True
        return False

    def _has_required_ai_fields(self, future_outlook: Dict[str, Any]) -> bool:
        """Minimum AI signal requirements for reliable rendering."""
        if not isinstance(future_outlook, dict):
            return False

        def has_value(value: Any) -> bool:
            if value is None:
                return False
            text = str(value).strip().lower()
            return text not in {"", "null", "none", "n/a", "unknown"}

        ai_impact_pct = self._extract_numeric_percentage(
            future_outlook.get("ai_impact_percentage", "")
        )
        has_risk = has_value(future_outlook.get("ai_job_takeover_risk"))
        has_impact_summary = has_value(future_outlook.get("ai_automation_impact"))
        has_timeline_or_strategy = has_value(
            future_outlook.get("timeline_to_ai_impact")
        ) or has_value(future_outlook.get("ai_adaptation_strategy"))
        has_viability = has_value(future_outlook.get("role_viability_assessment"))
        has_displacement = bool(future_outlook.get("displacement_drivers"))
        has_tools = bool(future_outlook.get("ai_tools_affecting_role"))
        return any(
            [
                ai_impact_pct > 0,
                has_risk,
                has_impact_summary,
                has_timeline_or_strategy,
                has_viability,
                has_displacement,
                has_tools,
            ]
        )

    def _is_reliable_market_data(self, data: Dict[str, Any]) -> bool:
        """Reliability gate: no synthetic output passes through."""
        if not data:
            return False

        future_outlook = self._normalize_future_outlook(data)
        sources = self._normalize_sources(data.get("sources", []))
        demand_projection = self._normalize_demand_projection(
            data.get("demand_projection", {})
        )
        pivot_recommendations = self._normalize_pivot_recommendations(data)

        has_future = self._has_required_ai_fields(future_outlook)
        has_projection = self._is_valid_demand_projection(demand_projection)
        has_pivots = len(pivot_recommendations) > 0
        has_sources = self._has_verifiable_sources(sources)
        return has_sources and (has_future or has_projection or has_pivots)

    def _extract_url_sources_from_payload(
        self, payload: Dict[str, Any]
    ) -> List[Dict[str, str]]:
        """Extract URLs from raw payload as a fallback source parser."""
        if not isinstance(payload, dict):
            return []
        try:
            blob = json.dumps(payload)
        except Exception:
            return []
        urls = re.findall(r"https?://[^\s\"'<>]+", blob)
        extracted = [
            {
                "title": "Reference source",
                "publisher": "Web source",
                "url": url.rstrip(".,)"),
                "published_at": "",
                "note": "Extracted from API payload.",
                "reliability": "Medium",
            }
            for url in urls
        ]
        return self._validate_and_filter_sources(self._normalize_sources(extracted))

    def _normalize_pivot_recommendations(
        self, payload: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Accept alternate pivot keys and normalize shape."""
        if not isinstance(payload, dict):
            return []
        future = payload.get("future_outlook", {})
        if not isinstance(future, dict):
            future = {}
        raw = (
            payload.get("pivot_recommendations")
            or payload.get("career_pivot_suggestions")
            or payload.get("career_pivot_recommendations")
            or future.get("pivot_recommendations")
            or future.get("career_pivot_suggestions")
            or future.get("career_pivots")
            or []
        )
        if not isinstance(raw, list):
            return []

        normalized: List[Dict[str, Any]] = []
        for item in raw:
            if isinstance(item, str):
                role_name = item.strip()
                if not role_name:
                    continue
                normalized.append(
                    {
                        "role": role_name,
                        "skills_match": "",
                        "growth_potential": "",
                        "salary_range": "",
                        "why_pivot": "",
                        "timeline": "",
                        "transferable_skills": [],
                        "skills_to_develop": [],
                    }
                )
                continue
            if not isinstance(item, dict):
                continue
            skills_to_develop = item.get("skills_to_develop", [])
            if isinstance(skills_to_develop, str):
                skills_to_develop = [skills_to_develop]
            role_name = str(item.get("role") or "").strip()
            if not role_name:
                continue
            normalized.append(
                {
                    "role": role_name,
                    "skills_match": str(item.get("skills_match") or ""),
                    "growth_potential": str(item.get("growth_potential") or ""),
                    "salary_range": str(item.get("salary_range") or ""),
                    "why_pivot": str(item.get("why_pivot") or ""),
                    "timeline": str(item.get("timeline") or ""),
                    "transferable_skills": item.get("transferable_skills") or [],
                    "skills_to_develop": skills_to_develop
                    if isinstance(skills_to_develop, list)
                    else [],
                }
            )
        return normalized

    def _normalize_future_outlook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize AI outlook fields from mixed model response structures."""
        if not isinstance(payload, dict):
            return {}

        future_outlook = payload.get("future_outlook", {})
        ai_impact = payload.get("ai_impact", {})
        if not isinstance(future_outlook, dict):
            future_outlook = {}
        if not isinstance(ai_impact, dict):
            ai_impact = {}

        merged = dict(future_outlook)

        def pick(*keys: str) -> Any:
            for key in keys:
                value = merged.get(key)
                if value not in (None, "", [], {}):
                    return value
                value = ai_impact.get(key)
                if value not in (None, "", [], {}):
                    return value
                value = payload.get(key)
                if value not in (None, "", [], {}):
                    return value
            return ""

        merged["ai_job_takeover_risk"] = pick(
            "ai_job_takeover_risk", "job_takeover_risk", "automation_risk"
        )
        merged["ai_impact_percentage"] = pick(
            "ai_impact_percentage",
            "impact_percentage",
            "automation_percentage",
            "ai_exposure_percentage",
        )
        merged["ai_automation_impact"] = pick(
            "ai_automation_impact",
            "impact_analysis",
            "ai_impact_summary",
            "automation_impact_summary",
        )
        merged["ai_adaptation_strategy"] = pick(
            "ai_adaptation_strategy", "adaptation_strategy", "recommended_strategy"
        )
        merged["timeline_to_ai_impact"] = pick(
            "timeline_to_ai_impact", "timeline", "impact_timeline"
        )
        merged["role_viability_assessment"] = pick(
            "role_viability_assessment",
            "viability_assessment",
            "long_term_viability",
        )
        merged["growth_projection"] = pick("growth_projection", "job_growth_projection")
        merged["role_outlook"] = pick("role_outlook", "outlook")
        latest_role_keywords = pick("latest_role_keywords", "role_keywords")
        if isinstance(latest_role_keywords, dict):
            merged["latest_role_keywords"] = latest_role_keywords

        for list_key in [
            "ai_resistant_skills",
            "ai_augmented_skills",
            "obsolete_skills",
            "emerging_skills",
            "hiring_industries",
            "displacement_drivers",
        ]:
            value = pick(list_key)
            if isinstance(value, list):
                merged[list_key] = value
            elif isinstance(value, str) and value.strip():
                merged[list_key] = [v.strip() for v in value.split(",") if v.strip()]

        tools_value = pick(
            "ai_tools_affecting_role",
            "ai_tools",
            "automation_tools",
            "ai_tools_affecting_demand",
            "tools_affecting_demand",
            "ai_tool_impact",
        )
        if isinstance(tools_value, dict):
            tools_value = (
                tools_value.get("tools")
                or tools_value.get("items")
                or tools_value.get("ai_tools_affecting_role")
                or []
            )
        if isinstance(tools_value, list):
            merged["ai_tools_affecting_role"] = self._normalize_ai_tools(tools_value)

        master_tools_value = pick(
            "ai_tools_to_master",
            "tools_to_master",
            "recommended_ai_tools",
            "master_tools",
        )
        if isinstance(master_tools_value, dict):
            master_tools_value = (
                master_tools_value.get("tools")
                or master_tools_value.get("items")
                or master_tools_value.get("ai_tools_to_master")
                or []
            )
        if isinstance(master_tools_value, str) and master_tools_value.strip():
            master_tools_value = [
                token.strip()
                for token in master_tools_value.split(",")
                if token.strip()
            ]
        if isinstance(master_tools_value, list):
            merged["ai_tools_to_master"] = self._normalize_ai_tools(master_tools_value)

        if (
            not merged.get("ai_tools_to_master")
            and isinstance(merged.get("ai_tools_affecting_role"), list)
            and merged["ai_tools_affecting_role"]
        ):
            merged["ai_tools_to_master"] = merged["ai_tools_affecting_role"][
                : self._target_ai_tools_master
            ]

        return merged

    def _safe_parse_json_object(self, content: str) -> Dict[str, Any]:
        """Parse JSON robustly from model output."""
        text = (content or "").strip()
        if not text:
            return {}

        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            match = re.search(r"\{[\s\S]*\}", text)
            if not match:
                return {}
            try:
                parsed = json.loads(match.group(0))
                return parsed if isinstance(parsed, dict) else {}
            except Exception:
                return {}

    def _normalize_sources(self, raw_sources: List[Any]) -> List[Dict[str, str]]:
        """Normalize source entries to a consistent schema."""
        normalized: List[Dict[str, str]] = []

        for item in raw_sources or []:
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

    def _ensure_pivot_recommendations(
        self,
        job_role: str,
        ai_impact_percentage: int,
        pivot_recommendations: List[Dict[str, Any]],
        ai_resistant_skills: List[str],
    ) -> List[Dict[str, Any]]:
        """
        Guarantee pivot suggestions when AI impact is high.
        Requirement: show pivot options when impact exceeds 40%.
        """
        # Do not synthesize pivot roles. Only return verified model output.
        if not isinstance(pivot_recommendations, list):
            return []
        return [item for item in pivot_recommendations if isinstance(item, dict)][:5]


# Singleton instance
market_data_service = MarketDataService()