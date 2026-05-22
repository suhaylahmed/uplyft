"""
Scraper Metrics — structured observability for the scraping infrastructure.

Tracks:
- Proxy success/failure counts and cooldowns
- Captcha detections
- Browser crashes and restarts
- Response timing per site
- Blocked/rate-limited requests
- Query cache hit/miss ratios
- Queue depth and wait times
- Scraper health score

Uses structlog for structured JSON logging suitable for Railway log drains.
"""

import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from threading import Lock
from typing import Dict, Optional

logger = logging.getLogger("scraper.metrics")


@dataclass
class _SiteMetrics:
    """Per-site scraping metrics."""
    requests: int = 0
    successes: int = 0
    failures: int = 0
    blocks: int = 0
    captchas: int = 0
    total_response_ms: float = 0.0
    last_request_at: float = 0.0
    last_error: Optional[str] = None


@dataclass
class _ProxyMetrics:
    """Per-proxy health metrics."""
    requests: int = 0
    successes: int = 0
    failures: int = 0
    consecutive_failures: int = 0
    cooldown_until: float = 0.0
    last_used_at: float = 0.0


class ScraperMetrics:
    """
    Singleton metrics collector for the scraping infrastructure.

    Thread-safe via a simple lock. Metrics are stored in-memory and
    periodically flushed to structured logs.
    """

    _instance: Optional["ScraperMetrics"] = None
    _lock = Lock()

    def __new__(cls) -> "ScraperMetrics":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._initialized = False
                    cls._instance = inst
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        self._sites: Dict[str, _SiteMetrics] = defaultdict(_SiteMetrics)
        self._proxies: Dict[str, _ProxyMetrics] = defaultdict(_ProxyMetrics)
        self._cache_hits: int = 0
        self._cache_misses: int = 0
        self._queue_submitted: int = 0
        self._queue_completed: int = 0
        self._browser_crashes: int = 0
        self._browser_restarts: int = 0
        self._start_time: float = time.time()
        self._mu = Lock()

    # ── Site metrics ──────────────────────────────────────────────────

    def record_request(self, site: str, duration_ms: float, success: bool,
                       blocked: bool = False, captcha: bool = False,
                       error: Optional[str] = None) -> None:
        """Record a scraping request outcome."""
        with self._mu:
            m = self._sites[site]
            m.requests += 1
            m.total_response_ms += duration_ms
            m.last_request_at = time.time()
            if success:
                m.successes += 1
            else:
                m.failures += 1
                m.last_error = error
            if blocked:
                m.blocks += 1
            if captcha:
                m.captchas += 1

        logger.info(
            "scraper_request",
            extra={
                "site": site,
                "duration_ms": round(duration_ms, 1),
                "success": success,
                "blocked": blocked,
                "captcha": captcha,
                "error": error,
            },
        )

    # ── Proxy metrics ─────────────────────────────────────────────────

    def record_proxy_use(self, proxy_id: str, success: bool,
                         error: Optional[str] = None) -> None:
        """Record proxy usage outcome."""
        with self._mu:
            p = self._proxies[proxy_id]
            p.requests += 1
            p.last_used_at = time.time()
            if success:
                p.successes += 1
                p.consecutive_failures = 0
            else:
                p.failures += 1
                p.consecutive_failures += 1

        if not success:
            logger.warning(
                "proxy_failure",
                extra={"proxy_id": proxy_id, "error": error,
                       "consecutive": self._proxies[proxy_id].consecutive_failures},
            )

    def set_proxy_cooldown(self, proxy_id: str, until: float) -> None:
        """Set a cooldown timestamp for a proxy."""
        with self._mu:
            self._proxies[proxy_id].cooldown_until = until
        logger.info("proxy_cooldown", extra={
            "proxy_id": proxy_id,
            "cooldown_seconds": round(until - time.time(), 1),
        })

    # ── Cache metrics ─────────────────────────────────────────────────

    def record_cache_hit(self, query_key: str) -> None:
        with self._mu:
            self._cache_hits += 1
        logger.info("cache_hit", extra={"query_key": query_key})

    def record_cache_miss(self, query_key: str) -> None:
        with self._mu:
            self._cache_misses += 1
        logger.debug("cache_miss", extra={"query_key": query_key})

    # ── Queue metrics ─────────────────────────────────────────────────

    def record_queue_submit(self) -> None:
        with self._mu:
            self._queue_submitted += 1

    def record_queue_complete(self) -> None:
        with self._mu:
            self._queue_completed += 1

    # ── Browser metrics ───────────────────────────────────────────────

    def record_browser_crash(self) -> None:
        with self._mu:
            self._browser_crashes += 1
        logger.error("browser_crash", extra={"total_crashes": self._browser_crashes})

    def record_browser_restart(self) -> None:
        with self._mu:
            self._browser_restarts += 1
        logger.info("browser_restart", extra={"total_restarts": self._browser_restarts})

    # ── Health summary ────────────────────────────────────────────────

    def get_health(self) -> dict:
        """Return a JSON-serialisable health summary."""
        with self._mu:
            total_cache = self._cache_hits + self._cache_misses
            cache_hit_rate = (
                round(self._cache_hits / total_cache * 100, 1)
                if total_cache > 0
                else 0.0
            )

            site_summary = {}
            for site, m in self._sites.items():
                avg_ms = (m.total_response_ms / m.requests) if m.requests > 0 else 0
                success_rate = (m.successes / m.requests * 100) if m.requests > 0 else 0
                site_summary[site] = {
                    "requests": m.requests,
                    "success_rate": round(success_rate, 1),
                    "avg_response_ms": round(avg_ms, 1),
                    "blocks": m.blocks,
                    "captchas": m.captchas,
                    "last_error": m.last_error,
                }

            proxy_summary = {}
            now = time.time()
            for pid, p in self._proxies.items():
                # Mask proxy URL for security
                masked = pid[:12] + "..." if len(pid) > 12 else pid
                proxy_summary[masked] = {
                    "requests": p.requests,
                    "successes": p.successes,
                    "failures": p.failures,
                    "consecutive_failures": p.consecutive_failures,
                    "in_cooldown": p.cooldown_until > now,
                }

            return {
                "uptime_seconds": round(time.time() - self._start_time, 1),
                "cache": {
                    "hits": self._cache_hits,
                    "misses": self._cache_misses,
                    "hit_rate_pct": cache_hit_rate,
                },
                "queue": {
                    "submitted": self._queue_submitted,
                    "completed": self._queue_completed,
                    "pending": self._queue_submitted - self._queue_completed,
                },
                "browsers": {
                    "crashes": self._browser_crashes,
                    "restarts": self._browser_restarts,
                },
                "sites": site_summary,
                "proxies": proxy_summary,
            }

    def log_health_summary(self) -> None:
        """Log the current health summary."""
        health = self.get_health()
        logger.info("scraper_health_summary", extra=health)
