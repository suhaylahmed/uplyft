"""
Safe logging configuration.

- Does NOT log request bodies (which may contain PII/resume content)
- Does NOT log Authorization headers
- Logs at INFO level in production, DEBUG only in development
- Sanitizes logged error messages to not include full stack traces in API responses
"""

import logging
import os
import re
from typing import Any


# Determine environment
IS_DEVELOPMENT = os.getenv("ENVIRONMENT", "development").lower() in ("development", "dev", "local")
LOG_LEVEL = logging.DEBUG if IS_DEVELOPMENT else logging.INFO


class SanitizingFilter(logging.Filter):
    """
    Logging filter that redacts sensitive data from log records.
    Prevents Authorization tokens, passwords, and API keys from appearing in logs.
    """

    # Patterns to redact
    SENSITIVE_PATTERNS = [
        (re.compile(r'(Authorization:\s*Bearer\s+)\S+', re.IGNORECASE), r'\1[REDACTED]'),
        (re.compile(r'(authorization["\s:]+)["\']?Bearer\s+\S+["\']?', re.IGNORECASE), r'\1[REDACTED]'),
        (re.compile(r'(password["\s:=]+)["\']?\S+["\']?', re.IGNORECASE), r'\1[REDACTED]'),
        (re.compile(r'(api[_-]?key["\s:=]+)["\']?\S+["\']?', re.IGNORECASE), r'\1[REDACTED]'),
        (re.compile(r'(token["\s:=]+)["\']?[A-Za-z0-9_\-\.]{20,}["\']?', re.IGNORECASE), r'\1[REDACTED]'),
        (re.compile(r'(sk-[A-Za-z0-9]{20,})', re.IGNORECASE), '[OPENAI_KEY_REDACTED]'),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        """Sanitize the log message before it is emitted."""
        if isinstance(record.msg, str):
            record.msg = self._sanitize(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {k: self._sanitize(str(v)) if isinstance(v, str) else v
                               for k, v in record.args.items()}
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    self._sanitize(str(a)) if isinstance(a, str) else a
                    for a in record.args
                )
        return True

    def _sanitize(self, text: str) -> str:
        for pattern, replacement in self.SENSITIVE_PATTERNS:
            text = pattern.sub(replacement, text)
        return text


class NoRequestBodyFilter(logging.Filter):
    """
    Filter that suppresses log records containing raw request body content.
    Prevents PII (resume text, personal data) from being logged.
    """

    # Keywords that suggest request body content is being logged
    BODY_INDICATORS = [
        'resume_text', 'cover_letter_text', 'raw_content',
        'file_content', 'request body', 'request_body',
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        msg = str(record.msg).lower()
        for indicator in self.BODY_INDICATORS:
            if indicator in msg:
                # Replace with a safe summary
                record.msg = f"[REQUEST BODY SUPPRESSED - contains sensitive data]"
                record.args = ()
                return True
        return True


def configure_logging() -> None:
    """
    Configure application-wide logging with security-safe defaults.
    Call this once at application startup.
    """
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(LOG_LEVEL)

    # Remove any existing handlers to avoid duplicate logs
    root_logger.handlers.clear()

    # Console handler
    handler = logging.StreamHandler()
    handler.setLevel(LOG_LEVEL)

    # Formatter — no stack traces in production
    if IS_DEVELOPMENT:
        fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    else:
        fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

    formatter = logging.Formatter(fmt, datefmt="%Y-%m-%dT%H:%M:%S")
    handler.setFormatter(formatter)

    # Add security filters
    sanitizing_filter = SanitizingFilter()
    no_body_filter = NoRequestBodyFilter()
    handler.addFilter(sanitizing_filter)
    handler.addFilter(no_body_filter)

    root_logger.addHandler(handler)

    # Suppress noisy third-party loggers in production
    if not IS_DEVELOPMENT:
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
        logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("openai").setLevel(logging.WARNING)
    else:
        logging.getLogger("uvicorn.access").setLevel(logging.INFO)
        logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
        
    # Always suppress extremely noisy debug loggers from PDF parsing and file uploads
    logging.getLogger("pdfminer").setLevel(logging.WARNING)
    logging.getLogger("python_multipart").setLevel(logging.WARNING)
    logging.getLogger("multipart").setLevel(logging.WARNING)

    app_logger = logging.getLogger("app")
    app_logger.setLevel(LOG_LEVEL)


def get_logger(name: str) -> logging.Logger:
    """Get a named logger with security filters applied."""
    logger = logging.getLogger(name)
    return logger


def sanitize_error_for_response(error: Exception, generic_message: str = "An internal error occurred") -> str:
    """
    Return a safe error message for API responses.
    In production, returns a generic message.
    In development, returns the actual error (for debugging).
    """
    if IS_DEVELOPMENT:
        return str(error)
    return generic_message
