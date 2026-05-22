"""
Groq API client service

Replaces Gemini with Groq for faster, cheaper LLM inference.
Uses Groq's high-speed inference for Llama, Mixtral, and Gemma models.

Install: pip install groq
Docs: https://console.groq.com/docs
"""

import asyncio
import json
import re
import time
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from functools import partial

from groq import Groq

from app.config import get_settings


class RateLimitTracker:
    """Track rate limit status to avoid repeated failed calls"""

    def __init__(self):
        self.quota_exhausted = False
        self.quota_reset_time: Optional[datetime] = None
        self.consecutive_failures = 0
        self.last_failure_time: Optional[datetime] = None

    def mark_quota_exhausted(self, retry_after_seconds: int = 3600):
        """Mark that quota is exhausted and set reset time"""
        self.quota_exhausted = True
        self.quota_reset_time = datetime.now() + timedelta(seconds=retry_after_seconds)
        self.consecutive_failures += 1
        self.last_failure_time = datetime.now()

    def mark_success(self):
        """Reset failure tracking on success"""
        self.quota_exhausted = False
        self.quota_reset_time = None
        self.consecutive_failures = 0

    def is_quota_available(self) -> bool:
        """Check if quota should be available now"""
        if not self.quota_exhausted:
            return True

        if self.quota_reset_time and datetime.now() > self.quota_reset_time:
            # Reset time has passed, try again
            self.quota_exhausted = False
            self.quota_reset_time = None
            return True

        return False

    def get_time_until_reset(self) -> Optional[int]:
        """Get seconds until quota resets"""
        if self.quota_reset_time:
            delta = self.quota_reset_time - datetime.now()
            return max(0, int(delta.total_seconds()))
        return None


class GroqClient:
    """Client for interacting with Groq API"""

    def __init__(self):
        self.settings = get_settings()
        self.rate_limit_tracker = RateLimitTracker()

        if not self.settings.groq_api_key:
            raise ValueError(
                "Missing groq_api_key in settings. Set GROQ_API_KEY in .env file."
            )

        # Initialize Groq client
        self.client = Groq(api_key=self.settings.groq_api_key)

        # Groq model priority list (FASTEST first for quick responses)
        self.model_priority_list = [
            "llama-3.1-8b-instant",  # FASTEST - use this for speed
            "gemma-7b-it",  # Very fast
            "mixtral-8x7b-32768",  # Good balance
            "llama-3.3-70b-versatile",  # Best quality, slower
            "llama-3.1-70b-versatile",  # Alternative 70B
        ]

        # Set default model from settings
        model_name = getattr(self.settings, "groq_model", None)
        if model_name:
            # Put user-specified model first
            if model_name in self.model_priority_list:
                self.model_priority_list.remove(model_name)
            self.model_priority_list.insert(0, model_name)
            self.model_name = model_name
        else:
            self.model_name = self.model_priority_list[0]

        self.current_model_index = 0
        print(f"⚡ Using Groq model: {self.model_name}")
        print(f"🔄 Fallback models: {self.model_priority_list[1:]}")

    def _get_next_model(self) -> Optional[str]:
        """Get the next model in the priority list"""
        self.current_model_index += 1
        if self.current_model_index < len(self.model_priority_list):
            return self.model_priority_list[self.current_model_index]
        return None

    def is_available(self) -> bool:
        """Check if Groq API is available (quota not exhausted)"""
        return self.rate_limit_tracker.is_quota_available()

    async def generate(self, prompt: str) -> Dict[str, Any]:
        """
        Generate content using Groq and parse JSON response.

        Args:
            prompt: The prompt to send to Groq

        Returns:
            Parsed JSON response from Groq

        Raises:
            ValueError: If generation fails or response is invalid
            QuotaExhaustedError: If quota is exhausted and no fallback available
        """
        # Check if we know quota is exhausted
        if not self.rate_limit_tracker.is_quota_available():
            time_until = self.rate_limit_tracker.get_time_until_reset()
            if time_until:
                minutes = time_until // 60
                raise QuotaExhaustedError(
                    f"Groq API quota exhausted. Please try again in {minutes} minutes.",
                    retry_after_seconds=time_until,
                )
            else:
                raise QuotaExhaustedError(
                    "Groq API quota exhausted. Please try again later or check your plan."
                )

        max_retries = 3
        max_model_switches = len(self.model_priority_list) - 1
        model_switches = 0

        for attempt in range(max_retries):
            try:
                print("\n" + "=" * 70)
                print(f"CALLING GROQ API (attempt {attempt + 1}/{max_retries})")
                print(f"MODEL: {self.model_name}")
                print("=" * 70)

                # Call Groq API with optimized settings for speed
                # Use asyncio.to_thread to run the synchronous Groq call in a thread pool
                print(f"⏱️  Sending request to Groq (async with 30s timeout)...")
                start_time = time.time()

                # Create the synchronous call function
                sync_call = partial(
                    self.client.chat.completions.create,
                    model=self.model_name,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a STRICT resume auditor. Return ONLY valid JSON.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.3,
                    max_tokens=4096,  # Reduced for faster response
                    top_p=0.95,
                    timeout=30,  # 30 second timeout for HTTP request
                )

                # Run the synchronous call in a thread with an overall timeout
                try:
                    response = await asyncio.wait_for(
                        asyncio.to_thread(sync_call),
                        timeout=35,  # Slightly longer than HTTP timeout to account for thread overhead
                    )
                except asyncio.TimeoutError:
                    elapsed = time.time() - start_time
                    print(f"⏱️  REQUEST TIMEOUT after {elapsed:.2f}s")
                    raise GroqAPIError(
                        f"Groq API request timed out after 30 seconds (total wait: {elapsed:.2f}s)"
                    )

                elapsed_time = time.time() - start_time
                print(f"✅ Groq response received in {elapsed_time:.2f}s")

                # Success! Reset failure tracking
                self.rate_limit_tracker.mark_success()

                # Extract text from response
                response_text = response.choices[0].message.content.strip()
                if not response_text:
                    raise ValueError("Empty response from Groq")

                print(f"\nRaw Groq Response (first 2000 chars):")
                print(response_text[:2000])
                print(f"\nTotal response length: {len(response_text)} characters")
                print("\n" + "=" * 70)

                # Remove markdown code blocks if present
                response_text = self._strip_code_fences(response_text)

                # Parse JSON
                try:
                    print("Attempting to parse JSON...")
                    parsed_response = json.loads(response_text)

                    if not isinstance(parsed_response, dict):
                        print(
                            f"ERROR: Response is not a dict, it's {type(parsed_response)}"
                        )
                        raise ValueError("Response is not a JSON object")

                    print(
                        f"Parsed JSON successfully. Keys: {list(parsed_response.keys())}"
                    )
                    print("✓ JSON validation successful\n")
                    return parsed_response

                except json.JSONDecodeError as e:
                    print(f"JSON parsing failed: {str(e)}")
                    print(f"Response length: {len(response_text)} characters")
                    print("Attempting to extract main JSON object from text...")

                    json_match = self._extract_main_json(response_text)
                    if json_match:
                        print(f"Extracted JSON length: {len(json_match)} characters")
                        print(f"Extracted JSON (first 500 chars): {json_match[:500]}")

                        try:
                            parsed_response = json.loads(json_match)
                            if not isinstance(parsed_response, dict):
                                raise ValueError(
                                    "Extracted content is not a JSON object"
                                )

                            print(
                                f"Extracted JSON keys: {list(parsed_response.keys())}"
                            )
                            print("✓ Extracted JSON validation successful\n")
                            return parsed_response

                        except json.JSONDecodeError as e2:
                            print(f"ERROR: Failed to parse extracted JSON: {str(e2)}")
                            if attempt < max_retries - 1:
                                print(f"Retrying... ({attempt + 2}/{max_retries})")
                                continue
                            raise ValueError(
                                f"Invalid JSON in extracted content: {str(e2)}"
                            )

                    else:
                        print("ERROR: Could not extract JSON from response")
                        if attempt < max_retries - 1:
                            print(f"Retrying... ({attempt + 2}/{max_retries})")
                            continue
                        raise ValueError(
                            "Could not extract valid JSON from Groq response"
                        )

            except asyncio.TimeoutError as e:
                elapsed = time.time() - start_time
                print(
                    f"\n⏱️  TIMEOUT ERROR on attempt {attempt + 1}: Request took {elapsed:.2f}s (limit: 30s)"
                )
                if attempt < max_retries - 1:
                    print(
                        f"Retrying with exponential backoff... ({attempt + 2}/{max_retries})"
                    )
                    await asyncio.sleep(2**attempt)  # Exponential backoff
                    continue
                print("=" * 70 + "\n")
                raise GroqAPIError(
                    f"Groq API timeout after {max_retries} attempts. The API is taking too long to respond."
                )

            except Exception as e:
                error_str = str(e)
                error_type = type(e).__name__

                # Log the full error for debugging
                print(f"\n❌ EXCEPTION on attempt {attempt + 1}:")
                print(f"   Type: {error_type}")
                print(f"   Message: {error_str[:200]}")
                import traceback

                traceback.print_exc()

                # Detect Rate Limit / Quota issues
                if any(
                    term in error_str.lower()
                    for term in ["429", "rate limit", "quota", "too many requests"]
                ):
                    print(f"\n⚠️  RATE LIMIT / QUOTA ISSUE on attempt {attempt + 1}")

                    # Try switching to next model
                    next_model = self._get_next_model()
                    if next_model and model_switches < max_model_switches:
                        model_switches += 1
                        print(f"🔄 Switching to alternative model: {next_model}")
                        self.model_name = next_model
                        continue  # Retry with new model

                    # All models exhausted
                    self.rate_limit_tracker.mark_quota_exhausted(
                        retry_after_seconds=3600
                    )

                    raise QuotaExhaustedError(
                        "Groq API rate limit exceeded. "
                        "You've reached your request limit.\n\n"
                        "Options:\n"
                        "1. Wait ~1 minute for rate limit reset\n"
                        "2. Upgrade your Groq plan at https://console.groq.com/settings/billing\n"
                        "3. Try a different API key",
                        retry_after_seconds=60,
                    )

                # Detect model errors (404, not found)
                if (
                    ("404" in error_str)
                    or ("not found" in error_str.lower())
                    or ("invalid model" in error_str.lower())
                ):
                    print(f"\nModel error detected: {error_str}")

                    # Try switching to next model
                    next_model = self._get_next_model()
                    if next_model and model_switches < max_model_switches:
                        model_switches += 1
                        print(f"🔄 Switching to alternative model: {next_model}")
                        self.model_name = next_model
                        continue  # Retry with new model

                    print("No alternative models available")

                # Detect timeout-related errors
                if any(
                    term in error_str.lower()
                    for term in ["timeout", "timed out", "time out"]
                ):
                    print(f"\n⏱️  TIMEOUT DETECTED on attempt {attempt + 1}")
                    if attempt < max_retries - 1:
                        print(f"Retrying... ({attempt + 2}/{max_retries})")
                        await asyncio.sleep(2**attempt)
                        continue

                print(
                    f"\n❌ ERROR on attempt {attempt + 1}: {error_type}: {error_str[:150]}"
                )
                if attempt < max_retries - 1:
                    print(f"Retrying... ({attempt + 2}/{max_retries})")
                    continue

                print("=" * 70 + "\n")
                raise GroqAPIError(
                    f"Groq API error after {max_retries} attempts: {error_str[:200]}"
                )

        raise GroqAPIError(
            f"Failed to get valid response from Groq after {max_retries} attempts"
        )

    def _strip_code_fences(self, text: str) -> str:
        """
        Remove markdown code fences like ```json ... ``` or ``` ... ```
        """
        t = text.strip()
        if t.startswith("```json"):
            t = t[7:]
        elif t.startswith("```"):
            t = t[3:]
        if t.endswith("```"):
            t = t[:-3]
        return t.strip()

    def _extract_main_json(self, text: str) -> str:
        """
        Extract the MAIN JSON object from text with proper bracket matching.
        """
        start_idx = text.find("{")
        if start_idx == -1:
            return ""

        depth = 0
        in_string = False
        escape_next = False

        for i in range(start_idx, len(text)):
            char = text[i]

            if escape_next:
                escape_next = False
                continue

            if char == "\\":
                escape_next = True
                continue

            if char == '"':
                in_string = not in_string
                continue

            if not in_string:
                if char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        return text[start_idx : i + 1]

        return ""


class GroqAPIError(Exception):
    """Base exception for Groq API errors"""

    pass


class RateLimitError(GroqAPIError):
    """Exception for rate limit errors with retry information"""

    def __init__(self, message: str, retry_after_seconds: Optional[int] = None):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class QuotaExhaustedError(GroqAPIError):
    """Exception for quota exhaustion"""

    def __init__(self, message: str, retry_after_seconds: Optional[int] = None):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds
