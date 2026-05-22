"""
Query Cache — temporary in-memory TTL cache for scrape results.

PURPOSE:
This is NOT a permanent jobs database. It is a short-lived anti-rate-limit
protection layer that prevents redundant scraping when the same (or similar)
query arrives within a short window.

BEHAVIOR:
- Cache key is derived from normalized query parameters
- TTL is 5-10 minutes (configurable via SCRAPER_CACHE_TTL_SECONDS)
- Expired entries are lazily evicted on access
- Periodic cleanup runs to prevent unbounded growth
- Thread-safe via asyncio.Lock

EXAMPLE KEY:
    "frontend_developer|us|fulltime|remote|junior"

INTEGRATION:
    from app.services.query_cache import get_query_cache
    cache = get_query_cache()
    cached = await cache.get(cache_key)
    if cached:
        return cached  # Skip scraping
    # ... scrape ...
    await cache.set(cache_key, results)
"""

import asyncio
import logging
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

logger = logging.getLogger("scraper.cache")

# Default TTL: 7 minutes
_DEFAULT_TTL = 420
# Maximum cache entries to prevent memory bloat
_MAX_ENTRIES = 200


@dataclass
class _CacheEntry:
    """A cached scrape result with expiration."""
    data: List[dict]
    created_at: float
    ttl: float
    hit_count: int = 0

    @property
    def is_expired(self) -> bool:
        return time.time() - self.created_at > self.ttl

    @property
    def age_seconds(self) -> float:
        return time.time() - self.created_at


class QueryCache:
    """
    Async-safe in-memory TTL cache for scrape results.

    Keyed by normalized query strings (see query_normalizer.py).
    """

    def __init__(self, ttl_seconds: Optional[int] = None, max_entries: int = _MAX_ENTRIES):
        self._ttl = ttl_seconds or int(os.getenv("SCRAPER_CACHE_TTL_SECONDS", str(_DEFAULT_TTL)))
        self._max_entries = max_entries
        self._store: Dict[str, _CacheEntry] = {}
        self._lock = asyncio.Lock()
        self._total_hits = 0
        self._total_misses = 0
        logger.info("QueryCache initialized: TTL=%ds, max_entries=%d", self._ttl, self._max_entries)

    async def get(self, key: str) -> Optional[List[dict]]:
        """
        Retrieve cached results for a query key.
        Returns None on miss or expiration.
        """
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self._total_misses += 1
                return None
            if entry.is_expired:
                del self._store[key]
                self._total_misses += 1
                logger.debug("Cache expired for key=%s (age=%.1fs)", key, entry.age_seconds)
                return None
            entry.hit_count += 1
            self._total_hits += 1
            logger.info(
                "Cache HIT: key=%s, age=%.1fs, hits=%d, results=%d",
                key, entry.age_seconds, entry.hit_count, len(entry.data),
            )
            return entry.data

    async def set(self, key: str, data: List[dict], ttl: Optional[float] = None) -> None:
        """
        Cache scrape results under a query key.
        Only caches non-empty results.
        """
        if not data:
            return

        async with self._lock:
            # Evict expired entries if we're at capacity
            if len(self._store) >= self._max_entries:
                self._evict_expired()
            # If still at capacity, evict oldest
            if len(self._store) >= self._max_entries:
                self._evict_oldest()

            self._store[key] = _CacheEntry(
                data=data,
                created_at=time.time(),
                ttl=ttl or self._ttl,
            )
            logger.info("Cache SET: key=%s, results=%d, ttl=%ds", key, len(data), ttl or self._ttl)

    async def invalidate(self, key: str) -> bool:
        """Remove a specific cache entry."""
        async with self._lock:
            if key in self._store:
                del self._store[key]
                return True
            return False

    async def clear(self) -> int:
        """Clear all cache entries. Returns count of removed entries."""
        async with self._lock:
            count = len(self._store)
            self._store.clear()
            logger.info("Cache cleared: %d entries removed", count)
            return count

    def _evict_expired(self) -> None:
        """Remove all expired entries (caller must hold lock)."""
        expired_keys = [k for k, v in self._store.items() if v.is_expired]
        for k in expired_keys:
            del self._store[k]
        if expired_keys:
            logger.debug("Evicted %d expired cache entries", len(expired_keys))

    def _evict_oldest(self) -> None:
        """Remove the oldest entry (caller must hold lock)."""
        if not self._store:
            return
        oldest_key = min(self._store, key=lambda k: self._store[k].created_at)
        del self._store[oldest_key]

    def get_stats(self) -> dict:
        """Return cache statistics for health endpoint."""
        total = self._total_hits + self._total_misses
        hit_rate = round(self._total_hits / total * 100, 1) if total > 0 else 0
        return {
            "entries": len(self._store),
            "max_entries": self._max_entries,
            "ttl_seconds": self._ttl,
            "total_hits": self._total_hits,
            "total_misses": self._total_misses,
            "hit_rate_pct": hit_rate,
        }


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_cache: Optional[QueryCache] = None


def get_query_cache() -> QueryCache:
    """Get or create the global QueryCache singleton."""
    global _cache
    if _cache is None:
        _cache = QueryCache()
    return _cache
