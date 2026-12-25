"""
Application configuration using Pydantic Settings
"""

from functools import lru_cache
from typing import Optional, List
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE_PATH = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=ENV_FILE_PATH)


def parse_cors_origins(value: str) -> List[str]:
    """Parse comma-separated CORS origins"""
    if not value:
        # Safe default: only localhost in development
        return [
            "http://localhost:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5174",
        ]
    origins = [origin.strip() for origin in value.split(",") if origin.strip()]
    # Reject wildcard origins — they must be explicit
    if "*" in origins:
        raise ValueError(
            "Wildcard '*' is not allowed in CORS_ORIGINS. "
            "Specify explicit origins (e.g. https://app.example.com)."
        )
    return origins


class Settings(BaseSettings):
    # OpenAI API Configuration
    openai_api_key: Optional[str] = None
    # Every AI call uses these. gpt-6 models only accept `temperature` with
    # reasoning_effort="none", and take `max_completion_tokens`, not `max_tokens`.
    openai_model: str = "gpt-6-luna"
    resume_parse_model: str = "gpt-6-luna"
    developer_alert_webhook_url: Optional[str] = None

    request_timeout: int = 60
    max_retries: int = 3
    google_client_id: Optional[str] = None

    # Job Search API (Active Jobs DB via RapidAPI)
    rapidapi_key: Optional[str] = None
    scraper_proxy_url: Optional[str] = None

    # Scraper Infrastructure
    scraper_browser_pool_size: int = 2
    scraper_cache_ttl_seconds: int = 420       # 7 minutes
    scraper_linkedin_concurrency: int = 1
    scraper_playwright_enabled: bool = True     # Set False to disable Playwright entirely
    scraper_max_linkedin_results: int = 25
    scraper_queue_enabled: bool = True

    # Payments
    razorpay_key_id: Optional[str] = None
    razorpay_key_secret: Optional[str] = None

    # Webhook secrets
    razorpay_webhook_secret: str = ""

    # Credit costs per feature
    credits_per_feature: dict = {
        "AI_REVIEW": 4,
        "ENHANCE_RESUME": 3,
        "ENHANCE_FIELD": 3,
        "JOB_MATCHES": 2,
        "TAILOR_TO_JD": 4,
        "RESUME_BUILDER": 2,
    }

    # Hackathon switch: Tailor to JD is open to every signed-in user at no credit
    # cost. Set TAILOR_IS_FREE=false (and the flag in frontend/src/config/pricing.js)
    # to bring the paywall back.
    tailor_is_free: bool = True

    # Supabase Storage
    supabase_url: Optional[str] = None
    supabase_service_key: Optional[str] = None
    supabase_bucket: str = "resumes"

    # Database
    database_url: Optional[str] = None

    # Session
    session_expire_days: int = 7

    # Environment
    environment: str = "development"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # CORS Configuration — computed property
    @property
    def cors_origins(self) -> List[str]:
        cors_env = os.getenv("CORS_ORIGINS", "")
        return parse_cors_origins(cors_env)

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in ("production", "prod")

    @property
    def is_hosted_environment(self) -> bool:
        return self.is_production or bool(os.getenv("RAILWAY_ENVIRONMENT"))


@lru_cache()
def get_settings():
    return Settings()


def _check_secret_entropy(key: str, min_length: int = 32) -> bool:
    """
    Check if a secret key has sufficient length and entropy.

    Args:
        key: The secret key to check
        min_length: Minimum required length

    Returns:
        True if key passes basic entropy checks
    """
    if not key:
        return False
    if len(key) < min_length:
        return False
    # Check for reasonable character variety
    has_upper = any(c.isupper() for c in key)
    has_lower = any(c.islower() for c in key)
    has_digit = any(c.isdigit() for c in key)
    has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in key)

    # Require at least 3 of 4 character types
    variety_score = sum([has_upper, has_lower, has_digit, has_special])
    return variety_score >= 3


def validate_config() -> None:
    """
    Validate that all required environment variables are set.
    Raises RuntimeError with the missing variable name if any are absent.
    Called at application startup.

    In production:
    - Enforces stricter checks for required keys
    - Validates SECRET_KEY entropy
    - Prevents startup with default/weak secrets
    """
    settings = get_settings()

    required_vars = {
        "OPENAI_API_KEY": settings.openai_api_key,
    }

    # In production, enforce stricter checks
    if settings.is_production:
        required_vars["GOOGLE_CLIENT_ID"] = settings.google_client_id

        # Check SECRET_KEY in production
        secret_key = getattr(settings, "secret_key", None) or os.getenv("SECRET_KEY")
        if not secret_key:
            raise RuntimeError(
                "SECRET_KEY is required in production. "
                "Set a strong random secret key (min 32 characters)."
            )
        if not _check_secret_entropy(secret_key):
            raise RuntimeError(
                "SECRET_KEY does not meet entropy requirements. "
                "Must be at least 32 characters with mixed case, digits, and special characters."
            )

        # Check for default/placeholder values
        placeholder_values = [
            "your_",
            "placeholder",
            "example",
            "test",
            "demo",
            "123456",
            "password",
        ]
        for var_name, value in required_vars.items():
            if value and any(
                p.lower() in str(value).lower() for p in placeholder_values
            ):
                raise RuntimeError(
                    f"{var_name} appears to contain a placeholder value. "
                    "Replace with actual credentials before starting production server."
                )

    missing = [name for name, value in required_vars.items() if not value]

    if missing:
        raise RuntimeError(
            f"Missing required environment variable(s): {', '.join(missing)}. "
            "Please set them in your .env file or environment before starting the server."
        )


def get_safe_config_summary() -> dict:
    """
    Returns a safe summary of configuration status.
    Only shows which keys are set, never their values.

    Use this for health checks and startup logging.
    """
    settings = get_settings()

    return {
        "environment": settings.environment,
        "is_production": settings.is_production,
        "is_hosted_environment": settings.is_hosted_environment,
        "keys_configured": {
            "OPENAI_API_KEY": bool(settings.openai_api_key),
            "GOOGLE_CLIENT_ID": bool(settings.google_client_id),
            "DATABASE_URL": bool(settings.database_url),
            "RAPIDAPI_KEY": bool(settings.rapidapi_key),
            "SCRAPER_PROXY_URL": bool(settings.scraper_proxy_url),
            "RAZORPAY_KEY_ID": bool(settings.razorpay_key_id),
        },
        "job_scraper": {
            "jobspy_enabled": True,
            "proxy_configured": bool(settings.scraper_proxy_url),
            "playwright_enabled": settings.scraper_playwright_enabled,
            "browser_pool_size": settings.scraper_browser_pool_size,
            "cache_ttl_seconds": settings.scraper_cache_ttl_seconds,
            "linkedin_concurrency": settings.scraper_linkedin_concurrency,
            "queue_enabled": settings.scraper_queue_enabled,
        },
        "cors_origins_count": len(settings.cors_origins),
    }
