"""
FastAPI application entry point
"""

import logging
import os
import re
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.config import get_safe_config_summary, get_settings, validate_config
from app.db.database import init_db, close_db
from app.routes.analyze import router as analyze_router
from app.routes.download import router as download_router
from app.routes.auth import router as auth_router
from app.routes.dashboard import router as dashboard_router
from app.routes.jobs import router as jobs_router
from app.routes.enhance import router as enhance_router
from app.routes.edit import router as edit_router
from app.routes.design_transfer import router as design_transfer_router
from app.routes.career_outlook import router as career_outlook_router
from app.routes.resume_builder import router as resume_builder_router
from app.routes.tailor_resume import router as tailor_resume_router
from app.routes.checkout import router as checkout_router
from app.routes.evaluation import router as evaluation_router
from app.routes.pipeline import router as pipeline_router
from app.routes.follow_ups import router as follow_ups_router
from app.routes.scanner import router as scanner_router
from app.routes.interview_prep import router as interview_prep_router
from app.routes.patterns import router as patterns_router
from app.routes.negotiation import router as negotiation_router
from app.routes.outreach import router as outreach_router
from app.routes.webhooks import router as webhooks_router
from app.routes.contact import router as contact_router
from app.services.job_search_service import is_jobspy_installed
from app.utils.logging_config import configure_logging


# ── Custom Rate Limit Key Function ─────────────────────────────────────────────


def rate_limit_key_func(request: Request) -> str:
    """
    Generate a rate limit key that prefers authenticated user ID over IP address.
    This allows authenticated users to have their own rate limit buckets while
    unauthenticated requests are tracked by IP.

    Key format:
    - Authenticated: "user:{user_id}"
    - Unauthenticated: "ip:{client_ip}"
    """
    # Try to get user ID from request state (set by auth middleware/dependency)
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return f"user:{user_id}"

    # Fallback to IP address
    return f"ip:{get_remote_address(request)}"


# Rate limiter — uses user ID when available, falls back to IP
limiter = Limiter(key_func=rate_limit_key_func, default_limits=["200/minute"])

# Configure logging before anything else
configure_logging()
logger = logging.getLogger(__name__)

# ── Request size limit ─────────────────────────────────────────────────────────

MAX_REQUEST_BODY_SIZE = 10 * 1024 * 1024  # 10 MB overall API limit


# ── Lifespan ───────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager - handles startup and shutdown
    """
    # Startup
    logger.info("Starting application...")

    # Log all registered routes
    logger.info("Registered routes:")
    for route in app.routes:
        if hasattr(route, "methods") and hasattr(route, "path"):
            methods = ", ".join(route.methods)
            logger.info(f"  {methods} {route.path}")

    # Validate required configuration
    try:
        validate_config()
        logger.info("Configuration validated successfully")
        logger.info("Safe configuration summary: %s", get_safe_config_summary())
        if is_jobspy_installed():
            logger.info("JobSpy dependency check passed: python-jobspy is installed")
        else:
            logger.error(
                "JobSpy dependency check failed: python-jobspy is not installed. "
                "Railway must install the requirements file that contains python-jobspy."
            )
    except RuntimeError as e:
        logger.warning("Configuration warning: %s", str(e))
        logger.warning("Some features may not work without required API keys.")
        logger.info("Safe configuration summary: %s", get_safe_config_summary())
        if not is_jobspy_installed():
            logger.error(
                "JobSpy dependency check failed: python-jobspy is not installed. "
                "Railway must install the requirements file that contains python-jobspy."
            )

    # Initialize database
    logger.info("Initializing database...")
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.warning("Database initialization failed: %s", type(e).__name__)
        logger.warning(
            "Running without database connection. Some features may not work."
        )

    # ── Scraper Infrastructure Startup ─────────────────────────────────────
    scraper_settings = get_settings()

    # Initialize proxy manager
    try:
        from app.services.proxy_manager import get_proxy_manager
        pm = get_proxy_manager()
        logger.info("ProxyManager initialized: %d proxies configured", pm.proxy_count)
    except Exception as e:
        logger.warning("ProxyManager init failed: %s", e)

    # Initialize browser pool (Playwright) if enabled
    browser_pool = None
    if scraper_settings.scraper_playwright_enabled:
        try:
            from app.services.scraper_browser_pool import get_browser_pool
            browser_pool = get_browser_pool()
            await browser_pool.start()
            logger.info("BrowserPool started: %s", browser_pool.get_status())
        except Exception as e:
            logger.warning("BrowserPool startup failed (Playwright fallback disabled): %s", e)
    else:
        logger.info("Playwright browser pool disabled via SCRAPER_PLAYWRIGHT_ENABLED=false")

    # Initialize query cache
    try:
        from app.services.query_cache import get_query_cache
        qc = get_query_cache()
        logger.info("QueryCache initialized: TTL=%ds", scraper_settings.scraper_cache_ttl_seconds)
    except Exception as e:
        logger.warning("QueryCache init failed: %s", e)

    yield

    # ── Shutdown ───────────────────────────────────────────────────────────
    # Shut down browser pool gracefully
    if browser_pool and browser_pool.is_available:
        try:
            await browser_pool.stop()
            logger.info("BrowserPool shut down")
        except Exception as e:
            logger.warning("BrowserPool shutdown error: %s", e)

    # Shut down scraper queue
    try:
        from app.services.scraper_queue import get_scraper_queue
        queue = get_scraper_queue()
        await queue.shutdown()
        logger.info("ScraperQueue shut down")
    except Exception as e:
        logger.warning("ScraperQueue shutdown error: %s", e)

    logger.info("Closing database connections...")
    close_db()
    logger.info("Database connections closed")



# ── Application ────────────────────────────────────────────────────────────────

# Initialize FastAPI app — debug=False enforced (never expose debug in production)
app = FastAPI(
    title="Resume Job Match API",
    description="AI-powered resume and job matching platform",
    version="1.0.0",
    lifespan=lifespan,
    debug=False,  # Never enable debug in production
)

origins = [
    # Development
    "http://localhost:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    # Production - Vercel deployments
    "https://rizzumex.vercel.app",
    "https://rizzumex-exgkvgvtv-suhaylahmeds-projects.vercel.app",
    # Production - Railway deployments
    "https://rizzumex-production.up.railway.app",
    "https://rizzumex.up.railway.app",
    # Production - Main frontend domain
    "https://www.uplyft.pro",
    "https://uplyft.pro",
]

# Add CORS Middleware — at very top to intercept all requests first
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"^https://rizzumex[a-z0-9-]*\.(vercel\.app|up\.railway\.app)$|^https://.*\.uplyft\.pro$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
    expose_headers=["X-Request-ID", "X-Credits-Charged"],
    max_age=600,  # Cache preflight response for 10 minutes
)

# Wire rate limiter to the app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Get settings
settings = get_settings()

logger.info("CORS configured with origins: %s", origins)

# ── HTTP Middleware (using @app.middleware to avoid BaseHTTPMiddleware issues) ─
# BaseHTTPMiddleware can interfere with CORS headers by wrapping responses.
# Using @app.middleware("http") avoids this problem entirely.


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Assign a unique request ID to each request for tracing."""
    request_id = request.headers.get("X-Request-ID")
    if not request_id:
        request_id = secrets.token_hex(16)
    request.state.request_id = request_id
    response = await call_next(request)
    # Skip header mutation on SSE streams — modifying headers on a StreamingResponse
    # after call_next() wraps the generator and breaks real-time flushing.
    if "text/event-stream" not in response.headers.get("content-type", ""):
        response.headers["X-Request-ID"] = request_id
        if getattr(request.state, "credits_charged", 0):
            response.headers["X-Credits-Charged"] = str(request.state.credits_charged)
    return response


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)
    # Do NOT mutate headers on SSE StreamingResponses — wrapping the generator
    # prevents real-time chunk flushing to the browser.
    if "text/event-stream" in response.headers.get("content-type", ""):
        return response
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = (
        "geolocation=(), microphone=(), camera=(), "
        "payment=(), usb=(), magnetometer=(), gyroscope=(), "
        "speaker=(), vibrate=(), fullscreen=(self)"
    )
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )
    return response


@app.middleware("http")
async def cors_fallback_middleware(request: Request, call_next):
    """
    Manual CORS headers fallback for defense-in-depth.
    Ensures CORS headers are present even on error responses.

    IMPORTANT: For SSE (text/event-stream) responses we must NOT inject headers
    after call_next() — doing so wraps the StreamingResponse generator and
    prevents chunks from being flushed to the browser in real time.
    The CORSMiddleware registered above handles SSE CORS correctly on its own.
    """
    origin = request.headers.get("origin")

    # List of allowed origins for header matching
    allowed_origins_check = origins + [
        "https://www.uplyft.pro",
        "https://uplyft.pro",
    ]

    # Check if origin matches allowed list or regex
    origin_allowed = (
        origin in allowed_origins_check or
        bool(re.match(r"^https://rizzumex[a-z0-9-]*\.(vercel\.app|up\.railway\.app)$|^https://.*\.uplyft\.pro$", origin or ""))
    )

    # Handle OPTIONS preflight requests
    if request.method == "OPTIONS" and origin_allowed:
        return JSONResponse(
            content={"message": "CORS preflight OK"},
            status_code=200,
            headers={
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Credentials": "true",
                "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Request-ID",
                "Access-Control-Max-Age": "600",
            }
        )

    # Process the request
    response = await call_next(request)

    # Skip header injection for SSE streams — CORSMiddleware already handles them
    # and any header mutation here wraps/buffers the streaming generator.
    if "text/event-stream" in response.headers.get("content-type", ""):
        return response

    # Add CORS headers to non-streaming responses if origin is allowed
    if origin_allowed:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"

    return response


@app.middleware("http")
async def request_size_limit_middleware(request: Request, call_next):
    """Reject requests whose Content-Length exceeds the limit."""
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            size = int(content_length)
            if size > MAX_REQUEST_BODY_SIZE:
                logger.warning(
                    "Request rejected: Content-Length %d exceeds limit %d",
                    size,
                    MAX_REQUEST_BODY_SIZE,
                )
                origin = request.headers.get("origin", "")
                resp = JSONResponse(
                    status_code=413,
                    content={
                        "detail": "Request body too large. Maximum allowed size is 10 MB."
                    },
                )
                # We will let CORSMiddleware naturally handle CORS logic if possible,
                # but if we must set them here on an aborted 413, we set them openly
                if origin:
                    resp.headers["Access-Control-Allow-Origin"] = origin
                    resp.headers["Access-Control-Allow-Credentials"] = "true"
                return resp
        except ValueError:
            pass
    return await call_next(request)


# ── Routes ─────────────────────────────────────────────────────────────────────


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"ok": True}


@app.get("/api/health")
async def api_health_check():
    """API Health check endpoint"""
    return {"ok": True}


@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Resume Job Match API", "docs": "/docs", "health": "/health"}


@app.get("/api/access")
def get_access_settings():
    return {"free_access": get_settings().free_access}


@app.get("/scraper/health")
async def scraper_health():
    """Scraper infrastructure health — browser pool, proxies, cache, queue, metrics."""
    result = {"ok": True}
    try:
        from app.services.scraper_metrics import ScraperMetrics
        metrics = ScraperMetrics().get_health()
        for site in metrics.get("sites", {}).values():
            site.pop("last_error", None)
        result["metrics"] = metrics
    except Exception:
        pass
    try:
        from app.services.proxy_manager import get_proxy_manager
        result["proxies"] = get_proxy_manager().get_status()
    except Exception:
        pass
    try:
        from app.services.query_cache import get_query_cache
        result["cache"] = get_query_cache().get_stats()
    except Exception:
        pass
    try:
        from app.services.scraper_queue import get_scraper_queue
        result["queue"] = get_scraper_queue().get_status()
    except Exception:
        pass
    try:
        from app.services.scraper_browser_pool import get_browser_pool
        result["browser_pool"] = get_browser_pool().get_status()
    except Exception:
        pass
    return result


# Include routers
app.include_router(analyze_router, prefix="/analyze", tags=["Analysis"])
app.include_router(enhance_router, prefix="/enhance", tags=["Enhancement"])
app.include_router(edit_router, prefix="/edit", tags=["Edit Resume"])
app.include_router(download_router, prefix="/download", tags=["Download"])
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])
app.include_router(jobs_router, prefix="/jobs", tags=["Jobs"])
app.include_router(
    design_transfer_router, prefix="/design-transfer", tags=["Design Transfer"]
)
app.include_router(career_outlook_router, prefix="/api/v1", tags=["Career Outlook"])
app.include_router(
    resume_builder_router, prefix="/resume-builder", tags=["Resume Builder"]
)
app.include_router(tailor_resume_router)  # Router already has prefix /api/tailor-resume
app.include_router(checkout_router, prefix="/api/checkout", tags=["Checkout"])
app.include_router(evaluation_router, prefix="/api/evaluate", tags=["Evaluation"])
app.include_router(pipeline_router, prefix="/api/pipeline", tags=["Pipeline"])
app.include_router(follow_ups_router, prefix="/api/follow-ups", tags=["Follow-ups"])
app.include_router(scanner_router, prefix="/api/scanner", tags=["Scanner"])
app.include_router(interview_prep_router, prefix="/api/interview-prep", tags=["Interview Prep"])
app.include_router(patterns_router, prefix="/api/patterns", tags=["Patterns"])
app.include_router(negotiation_router, prefix="/api/negotiation", tags=["Negotiation"])
app.include_router(outreach_router, prefix="/api/outreach", tags=["Outreach"])
app.include_router(webhooks_router, prefix="/api/webhooks", tags=["Webhooks"])
app.include_router(contact_router, prefix="/api/contact", tags=["Contact"])


# ── Custom Exception Handlers with CORS Support ─────────────────────────────
# These ensure CORS headers are present on ALL responses, including error responses
# which might otherwise bypass the CORS middleware.


_ALLOWED_ORIGIN_RE = re.compile(
    r"^https://rizzumex[a-z0-9-]*\.(vercel\.app|up\.railway\.app)$"
)
_EXPLICIT_ORIGINS = {
    "http://localhost:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "https://rizzumex.vercel.app",
    "https://rizzumex-exgkvgvtv-suhaylahmeds-projects.vercel.app",
    "https://rizzumex-production.up.railway.app",
    "https://rizzumex.up.railway.app",
}


def _add_cors_headers(response: JSONResponse, origin: str) -> JSONResponse:
    """Add CORS headers to a response if the origin is allowed."""
    if origin and (origin in _EXPLICIT_ORIGINS or _ALLOWED_ORIGIN_RE.match(origin)):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Methods"] = (
            "GET, POST, PUT, DELETE, OPTIONS, PATCH"
        )
        response.headers["Access-Control-Allow-Headers"] = (
            "Content-Type, Authorization, X-Request-ID"
        )
        response.headers["Vary"] = "Origin"
    return response


@app.exception_handler(HTTPException)
async def cors_http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions and ensure CORS headers are present."""
    origin = request.headers.get("origin", "")

    detail = exc.detail
    
    # Map technical status codes to friendly, non-technical messages
    # if detail is a string (don't override structured objects like 402 detail)
    if isinstance(detail, str):
        detail_lower = detail.lower()
        # Specific mappings for technical strings
        if "quota" in detail_lower or "rate limit" in detail_lower or "openai" in detail_lower:
            detail = "Our AI is currently very busy. Please try again in a few minutes."
            # Alert developer in background
            from app.services.notification_service import NotificationService
            import asyncio
            asyncio.create_task(NotificationService().notify_api_exhaustion("OpenAI", exc.detail))
            
        elif "jsearch" in detail_lower or "rapidapi" in detail_lower:
            detail = "Job search is temporarily unavailable. Please try again shortly."
            # Alert developer in background
            from app.services.notification_service import NotificationService
            import asyncio
            asyncio.create_task(NotificationService().notify_api_exhaustion("RapidAPI/JSearch", exc.detail))
            
        elif "credit" in detail_lower or "insufficient" in detail_lower:
            detail = "You've run out of credits. Please try again later or top up to continue!"
        elif "upgrade" in detail_lower:
            detail = "This feature is part of our premium plan. Upgrade to unlock it!"
        elif exc.status_code == 401:
            detail = "Please sign in to continue."
        elif exc.status_code == 403:
            detail = "This feature is part of our premium plan. Upgrade to unlock it!"
        elif exc.status_code == 404:
            detail = "We couldn't find what you were looking for."
        elif exc.status_code == 429:
            detail = "Our AI is currently very busy. Please try again in a few minutes."
        elif exc.status_code >= 500:
            detail = "Something went wrong on our end. Please try again later."
        elif "failed" in detail_lower or "error" in detail_lower:
            detail = "Oops! Something went wrong. Please check your inputs and try again."

    response = JSONResponse(
        status_code=exc.status_code,
        content={"detail": detail},
        headers=exc.headers or {},
    )

    return _add_cors_headers(response, origin)


@app.exception_handler(RequestValidationError)
async def cors_validation_exception_handler(
    request: Request, exc: RequestValidationError
):
    """Handle request validation errors and ensure CORS headers are present."""
    origin = request.headers.get("origin", "")

    errors = []
    for error in exc.errors():
        errors.append(
            {
                "loc": error.get("loc", []),
                "msg": error.get("msg", ""),
                "type": error.get("type", ""),
            }
        )

    response = JSONResponse(
        status_code=422,
        content={"detail": "Something's not quite right with the information provided. Please check and try again.", "errors": errors},
    )

    return _add_cors_headers(response, origin)


@app.exception_handler(Exception)
async def cors_exception_handler(request: Request, exc: Exception):
    """Handle generic exceptions and ensure CORS headers are present on error responses."""
    origin = request.headers.get("origin", "")

    logger.exception("Unhandled exception: %s", exc)
    
    exc_str = str(exc).lower()
    detail = "Something went wrong on our end. Please try again later."
    
    if "openai" in exc_str or "quota" in exc_str or "rate limit" in exc_str:
        detail = "Our AI is currently very busy. Please try again in a few minutes."
        from app.services.notification_service import NotificationService
        import asyncio
        asyncio.create_task(NotificationService().notify_api_exhaustion("OpenAI", str(exc)))
    elif "jsearch" in exc_str or "rapidapi" in exc_str:
        detail = "Job search is temporarily unavailable. Please try again shortly."
        from app.services.notification_service import NotificationService
        import asyncio
        asyncio.create_task(NotificationService().notify_api_exhaustion("RapidAPI/JSearch", str(exc)))

    response = JSONResponse(
        status_code=500,
        content={"detail": detail},
    )

    return _add_cors_headers(response, origin)


# Debug: Print all registered routes
print("=" * 60)
print("REGISTERED ROUTES:")
for route in app.routes:
    if hasattr(route, "methods") and hasattr(route, "path"):
        methods = ", ".join([m for m in route.methods if m != "HEAD"])
        print(f"  {methods} {route.path}")
print("=" * 60)
