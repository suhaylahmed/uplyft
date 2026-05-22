"""
Proxy Manager — intelligent proxy lifecycle management.

Features:
- Sticky sessions: assigns a proxy to a browser context and keeps it
- Cooldown tracking: temporarily disables proxies after failures
- Health monitoring: tracks success/failure per proxy
- Graceful fallback: continues without proxy if all are exhausted
- Support for multiple proxy formats (http://user:pass@host:port)

Design:
- Proxies are parsed from SCRAPER_PROXY_URL (comma-separated)
- Each proxy can be assigned to a "slot" (browser context index)
- Sticky assignment persists until the proxy fails repeatedly
- Automatic cooldown with exponential backoff (30s → 60s → 120s → 300s)
"""

import logging
import time
from dataclasses import dataclass, field
from threading import Lock
from typing import Dict, List, Optional

from app.services.scraper_metrics import ScraperMetrics

logger = logging.getLogger("scraper.proxy")


@dataclass
class ProxyState:
    """State tracking for a single proxy."""
    url: str
    successes: int = 0
    failures: int = 0
    consecutive_failures: int = 0
    cooldown_until: float = 0.0
    assigned_slot: Optional[int] = None
    last_used: float = 0.0

    @property
    def is_healthy(self) -> bool:
        return time.time() >= self.cooldown_until

    @property
    def masked_url(self) -> str:
        """Return masked proxy URL for logging (hide credentials)."""
        if "@" in self.url:
            parts = self.url.split("@")
            return f"***@{parts[-1]}"
        return self.url[:20] + "..."


# Cooldown durations in seconds — exponential backoff
_COOLDOWN_STEPS = [30, 60, 120, 300, 600]


class ProxyManager:
    """
    Manages proxy lifecycle with sticky sessions, cooldowns, and health tracking.

    Usage:
        pm = ProxyManager.from_env()
        proxy = pm.get_proxy_for_slot(0)  # Sticky assignment
        pm.report_success(proxy_url)
        pm.report_failure(proxy_url)       # Will cooldown after N failures
    """

    def __init__(self, proxy_urls: List[str]) -> None:
        self._lock = Lock()
        self._proxies: Dict[str, ProxyState] = {}
        self._slot_assignments: Dict[int, str] = {}
        self._metrics = ScraperMetrics()

        for url in proxy_urls:
            url = url.strip()
            if url:
                self._proxies[url] = ProxyState(url=url)

        logger.info(
            "ProxyManager initialized with %d proxies",
            len(self._proxies),
        )

    @classmethod
    def from_env(cls) -> "ProxyManager":
        """Create ProxyManager from SCRAPER_PROXY_URL environment variable."""
        from app.config import get_settings
        settings = get_settings()
        raw = settings.scraper_proxy_url or ""
        urls = [u.strip() for u in raw.split(",") if u.strip()]
        return cls(urls)

    @property
    def has_proxies(self) -> bool:
        return len(self._proxies) > 0

    @property
    def proxy_count(self) -> int:
        return len(self._proxies)

    def get_proxy_for_slot(self, slot: int) -> Optional[str]:
        """
        Get a proxy for a specific browser context slot.
        Uses sticky assignment — same slot gets same proxy unless it fails.
        """
        with self._lock:
            # Check existing sticky assignment
            if slot in self._slot_assignments:
                assigned_url = self._slot_assignments[slot]
                state = self._proxies.get(assigned_url)
                if state and state.is_healthy:
                    return assigned_url
                # Assigned proxy is in cooldown — reassign
                logger.info(
                    "Proxy %s in cooldown for slot %d, reassigning",
                    state.masked_url if state else "unknown",
                    slot,
                )

            # Find a healthy proxy not assigned to another slot
            assigned_proxies = set(self._slot_assignments.values())
            for url, state in self._proxies.items():
                if state.is_healthy and url not in assigned_proxies:
                    self._slot_assignments[slot] = url
                    state.assigned_slot = slot
                    logger.info(
                        "Assigned proxy %s to slot %d",
                        state.masked_url,
                        slot,
                    )
                    return url

            # All proxies assigned or in cooldown — try any healthy one
            for url, state in self._proxies.items():
                if state.is_healthy:
                    self._slot_assignments[slot] = url
                    state.assigned_slot = slot
                    return url

            # No healthy proxies available
            logger.warning("No healthy proxies available for slot %d", slot)
            return None

    def get_any_healthy_proxy(self) -> Optional[str]:
        """Get any available healthy proxy (non-sticky)."""
        with self._lock:
            for url, state in self._proxies.items():
                if state.is_healthy:
                    return url
        return None

    def get_healthy_proxies(self) -> List[str]:
        """Get list of all currently healthy proxy URLs."""
        with self._lock:
            return [
                url for url, state in self._proxies.items()
                if state.is_healthy
            ]

    def report_success(self, proxy_url: str) -> None:
        """Report a successful request through a proxy."""
        with self._lock:
            state = self._proxies.get(proxy_url)
            if not state:
                return
            state.successes += 1
            state.consecutive_failures = 0
            state.last_used = time.time()
        self._metrics.record_proxy_use(proxy_url, success=True)

    def report_failure(self, proxy_url: str, error: Optional[str] = None) -> None:
        """
        Report a failed request through a proxy.
        Applies cooldown after 3+ consecutive failures.
        """
        with self._lock:
            state = self._proxies.get(proxy_url)
            if not state:
                return
            state.failures += 1
            state.consecutive_failures += 1
            state.last_used = time.time()

            # Apply cooldown after 3 consecutive failures
            if state.consecutive_failures >= 3:
                step_idx = min(
                    state.consecutive_failures - 3,
                    len(_COOLDOWN_STEPS) - 1,
                )
                cooldown_secs = _COOLDOWN_STEPS[step_idx]
                state.cooldown_until = time.time() + cooldown_secs
                self._metrics.set_proxy_cooldown(proxy_url, state.cooldown_until)

                # Remove from slot assignment so it gets reassigned
                if state.assigned_slot is not None:
                    slot = state.assigned_slot
                    if self._slot_assignments.get(slot) == proxy_url:
                        del self._slot_assignments[slot]
                    state.assigned_slot = None

                logger.warning(
                    "Proxy %s entered cooldown for %ds (consecutive_failures=%d)",
                    state.masked_url,
                    cooldown_secs,
                    state.consecutive_failures,
                )

        self._metrics.record_proxy_use(proxy_url, success=False, error=error)

    def get_proxy_for_jobspy(self) -> List[str]:
        """
        Get proxy list formatted for JobSpy's proxies parameter.
        Returns healthy proxies as a list of URL strings.
        """
        return self.get_healthy_proxies()

    def get_status(self) -> dict:
        """Get status summary for health endpoint."""
        with self._lock:
            now = time.time()
            return {
                "total": len(self._proxies),
                "healthy": sum(1 for s in self._proxies.values() if s.is_healthy),
                "in_cooldown": sum(
                    1 for s in self._proxies.values()
                    if s.cooldown_until > now
                ),
                "proxies": [
                    {
                        "id": state.masked_url,
                        "healthy": state.is_healthy,
                        "successes": state.successes,
                        "failures": state.failures,
                        "consecutive_failures": state.consecutive_failures,
                        "assigned_slot": state.assigned_slot,
                    }
                    for state in self._proxies.values()
                ],
            }


# ---------------------------------------------------------------------------
# Module-level singleton (lazy init)
# ---------------------------------------------------------------------------

_manager: Optional[ProxyManager] = None
_init_lock = Lock()


def get_proxy_manager() -> ProxyManager:
    """Get or create the global ProxyManager singleton."""
    global _manager
    if _manager is None:
        with _init_lock:
            if _manager is None:
                _manager = ProxyManager.from_env()
    return _manager
