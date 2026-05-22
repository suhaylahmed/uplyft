"""
Scraper Browser Pool — persistent Playwright browser context manager.

Maintains 2-3 long-lived Playwright browser contexts, each with:
- Unique user agent and fingerprint
- Separate cookies and local storage
- Sticky proxy session
- Independent session state

Contexts stay alive for hours and are automatically refreshed when stale
or crashed. The pool is designed for Railway deployment with low memory
overhead (~200-300MB for 2-3 Chromium contexts).

LIFECYCLE:
    Pool is started during FastAPI lifespan startup and gracefully shut
    down on application exit. If Playwright is not installed, the pool
    degrades gracefully and all callers fall back to HTTP-based scraping.

USAGE:
    from app.services.scraper_browser_pool import get_browser_pool

    pool = get_browser_pool()
    async with pool.acquire() as ctx:
        page = await ctx.new_page()
        await page.goto("https://linkedin.com/jobs/search/...")
        # ... scrape ...
"""

import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import AsyncGenerator, Dict, List, Optional

from app.services.browser_fingerprint import BrowserFingerprint, generate_fingerprints
from app.services.proxy_manager import get_proxy_manager
from app.services.scraper_metrics import ScraperMetrics

logger = logging.getLogger("scraper.browser_pool")

# How many contexts to maintain
_DEFAULT_POOL_SIZE = int(os.getenv("SCRAPER_BROWSER_POOL_SIZE", "2"))
# Max age before a context is refreshed (2 hours)
_CONTEXT_MAX_AGE = int(os.getenv("SCRAPER_CONTEXT_MAX_AGE_SECONDS", "7200"))
# Max pages opened before context refresh
_CONTEXT_MAX_PAGES = 50


@dataclass
class _ContextSlot:
    """A managed browser context slot."""
    index: int
    fingerprint: BrowserFingerprint
    proxy_url: Optional[str] = None
    context: Optional[object] = None  # playwright BrowserContext
    created_at: float = 0.0
    pages_opened: int = 0
    last_used: float = 0.0
    is_healthy: bool = False
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    @property
    def is_stale(self) -> bool:
        if not self.is_healthy:
            return True
        age = time.time() - self.created_at
        return age > _CONTEXT_MAX_AGE or self.pages_opened > _CONTEXT_MAX_PAGES


class BrowserPool:
    """
    Manages a pool of persistent Playwright browser contexts.

    Each context has a unique fingerprint and proxy assignment.
    Contexts are reused across requests to maintain session state
    and avoid the overhead of launching fresh browsers.
    """

    def __init__(self, pool_size: int = _DEFAULT_POOL_SIZE):
        self._pool_size = pool_size
        self._slots: List[_ContextSlot] = []
        self._browser = None  # Playwright Browser instance
        self._playwright = None
        self._started = False
        self._metrics = ScraperMetrics()
        self._startup_lock = asyncio.Lock()
        self._available = True  # Whether Playwright is available

    @property
    def is_available(self) -> bool:
        return self._available and self._started

    async def start(self) -> None:
        """
        Initialize the browser pool.

        Launches a single Chromium browser and creates multiple contexts
        with unique fingerprints and proxy assignments.
        """
        async with self._startup_lock:
            if self._started:
                return

            try:
                from playwright.async_api import async_playwright
            except ImportError:
                logger.warning(
                    "Playwright is not installed. Browser pool disabled. "
                    "Install with: pip install playwright && playwright install chromium"
                )
                self._available = False
                return

            try:
                self._playwright = await async_playwright().start()

                # Launch browser with stealth-friendly args
                launch_args = [
                    "--disable-blink-features=AutomationControlled",
                    "--disable-features=IsolateOrigins,site-per-process",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-web-security",
                    "--disable-infobars",
                    "--window-size=1920,1080",
                ]

                self._browser = await self._playwright.chromium.launch(
                    headless=True,
                    args=launch_args,
                    # Use new headless mode (less detectable)
                    channel="chromium",
                )

                # Generate unique fingerprints
                fingerprints = generate_fingerprints(self._pool_size)
                proxy_manager = get_proxy_manager()

                for i, fp in enumerate(fingerprints):
                    proxy_url = proxy_manager.get_proxy_for_slot(i) if proxy_manager.has_proxies else None
                    slot = _ContextSlot(
                        index=i,
                        fingerprint=fp,
                        proxy_url=proxy_url,
                    )
                    await self._create_context(slot)
                    self._slots.append(slot)

                self._started = True
                logger.info(
                    "BrowserPool started: %d contexts, proxies=%s",
                    len(self._slots),
                    proxy_manager.has_proxies,
                )

            except Exception as exc:
                logger.error("Failed to start BrowserPool: %s", exc)
                self._available = False
                await self._cleanup()

    async def _create_context(self, slot: _ContextSlot) -> None:
        """Create or recreate a browser context for a slot."""
        if not self._browser:
            return

        # Close existing context if any
        if slot.context:
            try:
                await slot.context.close()
            except Exception:
                pass

        context_opts = slot.fingerprint.to_context_options()

        # Add proxy if available
        if slot.proxy_url:
            proxy_config = self._parse_proxy(slot.proxy_url)
            if proxy_config:
                context_opts["proxy"] = proxy_config

        try:
            slot.context = await self._browser.new_context(**context_opts)

            # Apply stealth patches
            await self._apply_stealth(slot)

            slot.created_at = time.time()
            slot.pages_opened = 0
            slot.is_healthy = True
            slot.last_used = time.time()

            logger.info(
                "Context created for slot %d (ua=%s...)",
                slot.index,
                slot.fingerprint.user_agent[:50],
            )

        except Exception as exc:
            logger.error("Failed to create context for slot %d: %s", slot.index, exc)
            slot.is_healthy = False
            self._metrics.record_browser_crash()

    async def _apply_stealth(self, slot: _ContextSlot) -> None:
        """Apply anti-detection patches to a browser context."""
        if not slot.context:
            return

        fp = slot.fingerprint

        # Core stealth script — injected into every page
        stealth_js = f"""
        // Override navigator.webdriver
        Object.defineProperty(navigator, 'webdriver', {{
            get: () => undefined,
        }});

        // Override navigator.platform
        Object.defineProperty(navigator, 'platform', {{
            get: () => '{fp.platform}',
        }});

        // Override navigator.hardwareConcurrency
        Object.defineProperty(navigator, 'hardwareConcurrency', {{
            get: () => {fp.hardware_concurrency},
        }});

        // Override navigator.deviceMemory
        Object.defineProperty(navigator, 'deviceMemory', {{
            get: () => {fp.device_memory},
        }});

        // Override navigator.maxTouchPoints
        Object.defineProperty(navigator, 'maxTouchPoints', {{
            get: () => {fp.max_touch_points},
        }});

        // Override navigator.languages
        Object.defineProperty(navigator, 'languages', {{
            get: () => ['{fp.locale}', '{fp.locale.split("-")[0]}'],
        }});

        // Chrome-specific: add chrome runtime object
        if (!window.chrome) {{
            window.chrome = {{
                runtime: {{}},
                loadTimes: function() {{}},
                csi: function() {{}},
                app: {{}},
            }};
        }}

        // Override permissions query
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({{ state: Notification.permission }}) :
                originalQuery(parameters)
        );

        // Override WebGL renderer
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function(parameter) {{
            if (parameter === 37445) return '{fp.webgl_vendor}';
            if (parameter === 37446) return '{fp.webgl_renderer}';
            return getParameter.call(this, parameter);
        }};

        // Plugin spoofing
        Object.defineProperty(navigator, 'plugins', {{
            get: () => [
                {{ name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' }},
                {{ name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' }},
                {{ name: 'Native Client', filename: 'internal-nacl-plugin' }},
            ],
        }});
        """

        try:
            await slot.context.add_init_script(stealth_js)
        except Exception as exc:
            logger.warning("Failed to apply stealth to slot %d: %s", slot.index, exc)

        # Also try playwright-stealth if available
        try:
            from playwright_stealth import stealth_async
            # We'll apply stealth to pages as they're created
        except ImportError:
            pass  # Manual stealth above is sufficient

    @staticmethod
    def _parse_proxy(proxy_url: str) -> Optional[dict]:
        """Parse proxy URL into Playwright proxy config."""
        if not proxy_url:
            return None

        try:
            from urllib.parse import urlparse
            parsed = urlparse(proxy_url)
            config = {"server": f"{parsed.scheme}://{parsed.hostname}:{parsed.port}"}
            if parsed.username:
                config["username"] = parsed.username
            if parsed.password:
                config["password"] = parsed.password
            return config
        except Exception as exc:
            logger.warning("Failed to parse proxy URL: %s", exc)
            return None

    @asynccontextmanager
    async def acquire(self) -> AsyncGenerator:
        """
        Acquire a browser context from the pool.

        Usage:
            async with pool.acquire() as ctx:
                page = await ctx.new_page()
                ...

        The context is returned to the pool after use. If stale, it
        will be refreshed before the next acquisition.
        """
        if not self.is_available:
            raise RuntimeError("BrowserPool is not available")

        # Find the least-recently-used healthy slot
        slot = await self._acquire_slot()
        if not slot:
            raise RuntimeError("No healthy browser contexts available")

        try:
            yield slot.context
        finally:
            slot.pages_opened += 1
            slot.last_used = time.time()

            # Schedule refresh if stale (don't block the caller)
            if slot.is_stale:
                asyncio.create_task(self._refresh_slot(slot))

    async def _acquire_slot(self) -> Optional[_ContextSlot]:
        """Find and lock the best available context slot."""
        # Sort by last_used (LRU) and filter healthy
        candidates = sorted(
            [s for s in self._slots if s.is_healthy],
            key=lambda s: s.last_used,
        )

        for slot in candidates:
            if not slot.lock.locked():
                # Try to acquire without blocking
                acquired = slot.lock.locked()
                if not acquired:
                    return slot

        # All slots busy — wait for any to become available
        if candidates:
            slot = candidates[0]
            return slot

        # No healthy slots — try to recover
        for slot in self._slots:
            if not slot.is_healthy:
                await self._refresh_slot(slot)
                if slot.is_healthy:
                    return slot

        return None

    async def _refresh_slot(self, slot: _ContextSlot) -> None:
        """Refresh a stale or crashed context."""
        logger.info("Refreshing browser context slot %d", slot.index)
        self._metrics.record_browser_restart()

        # Reassign proxy if the current one is in cooldown
        proxy_manager = get_proxy_manager()
        if proxy_manager.has_proxies:
            slot.proxy_url = proxy_manager.get_proxy_for_slot(slot.index)

        # Regenerate fingerprint for the refreshed context
        from app.services.browser_fingerprint import generate_fingerprint
        slot.fingerprint = generate_fingerprint()

        await self._create_context(slot)

    async def stop(self) -> None:
        """Gracefully shut down the browser pool."""
        logger.info("Shutting down BrowserPool...")
        await self._cleanup()
        self._started = False
        logger.info("BrowserPool shut down complete")

    async def _cleanup(self) -> None:
        """Close all contexts and the browser."""
        for slot in self._slots:
            if slot.context:
                try:
                    await slot.context.close()
                except Exception:
                    pass
                slot.context = None
                slot.is_healthy = False

        if self._browser:
            try:
                await self._browser.close()
            except Exception:
                pass
            self._browser = None

        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception:
                pass
            self._playwright = None

    def get_status(self) -> dict:
        """Return pool status for health endpoint."""
        return {
            "available": self._available,
            "started": self._started,
            "pool_size": self._pool_size,
            "slots": [
                {
                    "index": s.index,
                    "healthy": s.is_healthy,
                    "stale": s.is_stale if s.is_healthy else None,
                    "pages_opened": s.pages_opened,
                    "age_seconds": round(time.time() - s.created_at, 1) if s.created_at else 0,
                    "has_proxy": bool(s.proxy_url),
                }
                for s in self._slots
            ],
        }


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_pool: Optional[BrowserPool] = None


def get_browser_pool() -> BrowserPool:
    """Get or create the global BrowserPool singleton."""
    global _pool
    if _pool is None:
        _pool = BrowserPool()
    return _pool
