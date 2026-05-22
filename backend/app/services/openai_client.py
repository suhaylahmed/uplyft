"""
OpenAI client for LLM operations.
"""

import json
import logging
import re
from typing import Dict, Any, Optional

from openai import AsyncOpenAI

from app.config import get_settings

logger = logging.getLogger(__name__)


class OpenAIClient:
    """OpenAI LLM client for generating structured JSON responses."""

    def __init__(self, model: Optional[str] = None):
        self.settings = get_settings()
        self.max_tokens = 8192
        self._openai_client: Optional[AsyncOpenAI] = None

        if self.settings.openai_api_key:
            self._openai_client = AsyncOpenAI(api_key=self.settings.openai_api_key)
            # Use provided model, or default to openai_model (gpt-4o).
            # gpt-4o-mini is ONLY used when explicitly passed (e.g. resume parsing).
            if model:
                self.model = model
            else:
                self.model = getattr(self.settings, "openai_model", "gpt-4o")
        else:
            self.model = ""

    async def generate(
        self,
        prompt: str,
        response_schema: Optional[Dict[str, Any]] = None,
        use_google_search: bool = False,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Generate structured JSON output using OpenAI."""
        if self._openai_client is None:
            raise ValueError(
                "Missing API credentials. Set OPENAI_API_KEY in backend/.env."
            )

        return await self._generate_with_openai(
            prompt=prompt,
            response_schema=response_schema,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

    async def generate_with_web_search(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Generate structured JSON using OpenAI Responses API with live web search.

        Uses the web_search_preview built-in tool so GPT-4o can ground its
        response in real, current web content (job postings, industry reports, etc.)
        rather than training-data knowledge alone.

        Falls back to regular generate() if the Responses API call fails.
        """
        if self._openai_client is None:
            raise ValueError(
                "Missing API credentials. Set OPENAI_API_KEY in backend/.env."
            )

        try:
            response = await self._openai_client.responses.create(
                model=self.model or "gpt-4o",
                tools=[{"type": "web_search_preview"}],
                input=prompt,
                temperature=temperature if temperature is not None else 0.2,
                max_output_tokens=max_output_tokens or self.max_tokens,
            )
            text = getattr(response, "output_text", None) or ""
            if not text:
                # Try to extract text from output items directly
                for item in getattr(response, "output", []):
                    item_type = getattr(item, "type", "")
                    if item_type == "message":
                        for part in getattr(item, "content", []):
                            if getattr(part, "type", "") == "output_text":
                                text = getattr(part, "text", "") or ""
                                break
                    if text:
                        break

            if not text:
                raise ValueError("Empty response from OpenAI Responses API.")

            parsed = self._safe_parse_json(text)
            if isinstance(parsed, dict) and parsed:
                return parsed
            return {"response": text}

        except Exception as e:
            logger.warning(
                f"Responses API web search failed ({e}), falling back to regular generate()"
            )
            return await self._generate_with_openai(
                prompt=prompt,
                response_schema=None,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            )

    async def _generate_with_openai(
        self,
        prompt: str,
        response_schema: Optional[Dict[str, Any]],
        temperature: Optional[float],
        max_output_tokens: Optional[int],
    ) -> Dict[str, Any]:
        if self._openai_client is None:
            raise ValueError("OpenAI client is not configured.")

        base_payload = {
            "model": self.model or "gpt-4o",
            "messages": [
                {
                    "role": "system",
                    "content": "Return ONLY valid JSON. Do not include markdown fences.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2 if temperature is None else temperature,
            "max_tokens": max_output_tokens or self.max_tokens,
        }

        payload = dict(base_payload)
        payload["response_format"] = {"type": "json_object"}

        if isinstance(response_schema, dict) and response_schema:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "structured_output",
                    "schema": response_schema,
                    "strict": False,
                },
            }

        try:
            completion = await self._openai_client.chat.completions.create(**payload)
        except Exception:
            fallback_payload = dict(base_payload)
            fallback_payload["response_format"] = {"type": "json_object"}
            completion = await self._openai_client.chat.completions.create(
                **fallback_payload
            )

        content = ""
        try:
            content = (
                completion.choices[0].message.content
                if completion and completion.choices
                else ""
            ) or ""
        except Exception:
            content = ""

        content = str(content).strip()
        if not content:
            raise ValueError("Empty response from OpenAI model.")

        logger.info("[OpenAI] Raw response (first 200 chars): %s", content[:200] if content else "(empty)")
        parsed = self._safe_parse_json(content)
        if isinstance(parsed, dict) and parsed:
            return parsed
        return {"response": content}

    def _safe_parse_json(self, text: str) -> Dict[str, Any]:
        """Best-effort JSON object parsing."""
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

    def chat_completion(
        self, messages: list, max_tokens: int = 4000, temperature: float = 0.0
    ) -> Dict[str, Any]:
        """Synchronous chat completion wrapper for resume parsing.

        Uses a background thread to safely call async OpenAI SDK from within
        FastAPI's already-running event loop (asyncio.run() would crash).
        """
        import asyncio
        import concurrent.futures

        if not self._openai_client:
            raise ValueError(
                "OpenAI client is not configured. Set OPENAI_API_KEY in backend/.env."
            )

        async def _call():
            return await self._openai_client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )

        try:
            # Detect if we're inside an already-running event loop (e.g. FastAPI)
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            if loop and loop.is_running():
                # We're inside FastAPI — run in a separate thread with its own event loop
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    response = pool.submit(lambda: asyncio.run(_call())).result(timeout=60)
            else:
                # No running loop — safe to use asyncio.run directly
                response = asyncio.run(_call())

            content = response.choices[0].message.content if response.choices else ""
            if not content:
                raise ValueError("Empty response from OpenAI model.")
            logger.info("OpenAI chat_completion succeeded, model=%s, length=%d", self.model, len(content))
            return {"response": content}
        except Exception as e:
            logger.error(f"OpenAI chat completion error: {e}")
            raise
