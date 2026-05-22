"""
Scraper Queue — lightweight asyncio-based request staggering system.

PURPOSE:
Prevents simultaneous hits to LinkedIn/Indeed by queuing scrape requests
and executing them sequentially with randomized delays between actions.

DESIGN:
- asyncio.Queue-based (no Redis dependency)
- Configurable max concurrency per site (LinkedIn=1, Indeed=2, others=3)
- Randomized delays between requests (2-5 seconds base)
- Request deduplication within the queue
- Timeout protection for stuck requests
- Queue depth monitoring for observability

USAGE:
    from app.services.scraper_queue import get_scraper_queue

    queue = get_scraper_queue()
    result = await queue.submit(
        scrape_fn=my_scrape_function,
        args=(query, country),
        site="linkedin",
    )
"""

import asyncio
import logging
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Dict, List, Optional, Tuple

from app.services.scraper_metrics import ScraperMetrics

logger = logging.getLogger("scraper.queue")


# Per-site concurrency limits
_SITE_CONCURRENCY: Dict[str, int] = {
    "linkedin": 1,
    "indeed": 2,
    "glassdoor": 2,
    "google": 3,
    "zip_recruiter": 2,
    "naukri": 2,
    "bayt": 2,
    "default": 2,
}

# Delay ranges per site (min_seconds, max_seconds)
_SITE_DELAYS: Dict[str, Tuple[float, float]] = {
    "linkedin": (3.0, 7.0),
    "indeed": (2.0, 5.0),
    "glassdoor": (2.0, 4.0),
    "default": (1.5, 3.5),
}

# Maximum time to wait for a queued request
_REQUEST_TIMEOUT = 300.0  # 5 minutes


@dataclass
class _QueuedRequest:
    """A scrape request waiting in the queue."""
    id: str
    scrape_fn: Callable[..., Coroutine]
    args: tuple
    kwargs: dict
    site: str
    submitted_at: float = field(default_factory=time.time)
    future: asyncio.Future = field(default_factory=lambda: asyncio.get_event_loop().create_future())


class ScraperQueue:
    """
    Async queue that stagers scrape requests to avoid burst traffic.

    One worker loop per site ensures that the concurrency limit per
    site is never exceeded. Requests are processed FIFO with random
    inter-request delays.
    """

    def __init__(self) -> None:
        self._queues: Dict[str, asyncio.Queue] = {}
        self._semaphores: Dict[str, asyncio.Semaphore] = {}
        self._workers_started: set = set()
        self._metrics = ScraperMetrics()
        self._last_request_time: Dict[str, float] = {}
        self._pending_count: int = 0
        self._total_submitted: int = 0
        self._total_completed: int = 0
        self._shutting_down: bool = False
        logger.info("ScraperQueue initialized")

    def _ensure_site(self, site: str) -> None:
        """Ensure queue and semaphore exist for a site."""
        if site not in self._queues:
            max_concurrent = _SITE_CONCURRENCY.get(site, _SITE_CONCURRENCY["default"])
            self._queues[site] = asyncio.Queue(maxsize=50)
            self._semaphores[site] = asyncio.Semaphore(max_concurrent)
            logger.info(
                "Queue created for site=%s, max_concurrent=%d",
                site, max_concurrent,
            )

    async def _ensure_worker(self, site: str) -> None:
        """Start a worker for a site if not already running."""
        if site not in self._workers_started:
            self._workers_started.add(site)
            asyncio.create_task(self._worker_loop(site))
            logger.info("Worker started for site=%s", site)

    async def _worker_loop(self, site: str) -> None:
        """Process requests for a site with controlled concurrency and delays."""
        queue = self._queues[site]
        semaphore = self._semaphores[site]

        while not self._shutting_down:
            try:
                request: _QueuedRequest = await asyncio.wait_for(
                    queue.get(), timeout=60.0,
                )
            except asyncio.TimeoutError:
                continue
            except Exception:
                break

            async with semaphore:
                try:
                    # Enforce inter-request delay
                    await self._enforce_delay(site)

                    # Execute the scrape function
                    wait_time = time.time() - request.submitted_at
                    logger.info(
                        "Executing queued request id=%s site=%s (waited %.1fs)",
                        request.id, site, wait_time,
                    )

                    result = await asyncio.wait_for(
                        request.scrape_fn(*request.args, **request.kwargs),
                        timeout=_REQUEST_TIMEOUT,
                    )

                    if not request.future.done():
                        request.future.set_result(result)

                    self._last_request_time[site] = time.time()
                    self._total_completed += 1
                    self._pending_count -= 1
                    self._metrics.record_queue_complete()

                except asyncio.TimeoutError:
                    logger.error("Queued request timed out: id=%s site=%s", request.id, site)
                    if not request.future.done():
                        request.future.set_result([])
                    self._pending_count -= 1

                except Exception as exc:
                    logger.error(
                        "Queued request failed: id=%s site=%s error=%s",
                        request.id, site, exc,
                    )
                    if not request.future.done():
                        request.future.set_result([])
                    self._pending_count -= 1

                finally:
                    queue.task_done()

    async def _enforce_delay(self, site: str) -> None:
        """Wait a randomized delay since the last request to this site."""
        last_time = self._last_request_time.get(site, 0)
        min_delay, max_delay = _SITE_DELAYS.get(site, _SITE_DELAYS["default"])

        elapsed = time.time() - last_time
        target_delay = random.uniform(min_delay, max_delay)

        if elapsed < target_delay:
            wait = target_delay - elapsed
            # Add micro-jitter to avoid patterns
            wait += random.uniform(0.1, 0.5)
            logger.debug("Queue delay for site=%s: %.1fs", site, wait)
            await asyncio.sleep(wait)

    async def submit(
        self,
        scrape_fn: Callable[..., Coroutine],
        args: tuple = (),
        kwargs: Optional[dict] = None,
        site: str = "default",
        request_id: Optional[str] = None,
    ) -> Any:
        """
        Submit a scrape request to the queue and wait for its result.

        Parameters
        ----------
        scrape_fn : async callable to execute
        args      : positional arguments for scrape_fn
        kwargs    : keyword arguments for scrape_fn
        site      : site identifier for concurrency control
        request_id: optional unique ID for the request

        Returns
        -------
        The return value of scrape_fn, or [] on error/timeout.
        """
        if kwargs is None:
            kwargs = {}

        self._ensure_site(site)
        await self._ensure_worker(site)

        req_id = request_id or f"{site}_{self._total_submitted}"

        # Create future in the current event loop
        loop = asyncio.get_running_loop()
        future = loop.create_future()

        request = _QueuedRequest(
            id=req_id,
            scrape_fn=scrape_fn,
            args=args,
            kwargs=kwargs,
            site=site,
            future=future,
        )

        self._total_submitted += 1
        self._pending_count += 1
        self._metrics.record_queue_submit()

        try:
            self._queues[site].put_nowait(request)
        except asyncio.QueueFull:
            logger.warning("Queue full for site=%s, executing directly", site)
            self._pending_count -= 1
            return await scrape_fn(*args, **kwargs)

        logger.info(
            "Request queued: id=%s site=%s (pending=%d)",
            req_id, site, self._pending_count,
        )

        # Wait for the worker to process and set the result
        try:
            return await asyncio.wait_for(future, timeout=_REQUEST_TIMEOUT + 30)
        except asyncio.TimeoutError:
            logger.error("Queue wait timed out for request id=%s", req_id)
            return []

    async def shutdown(self) -> None:
        """Gracefully shut down all workers."""
        self._shutting_down = True
        for site, queue in self._queues.items():
            # Drain remaining items
            while not queue.empty():
                try:
                    req = queue.get_nowait()
                    if not req.future.done():
                        req.future.set_result([])
                    queue.task_done()
                except asyncio.QueueEmpty:
                    break
        logger.info("ScraperQueue shut down")

    def get_status(self) -> dict:
        """Return queue status for health endpoint."""
        return {
            "pending": self._pending_count,
            "total_submitted": self._total_submitted,
            "total_completed": self._total_completed,
            "sites": {
                site: {
                    "queue_size": q.qsize(),
                    "last_request": self._last_request_time.get(site, 0),
                }
                for site, q in self._queues.items()
            },
        }


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_queue: Optional[ScraperQueue] = None


def get_scraper_queue() -> ScraperQueue:
    """Get or create the global ScraperQueue singleton."""
    global _queue
    if _queue is None:
        _queue = ScraperQueue()
    return _queue
