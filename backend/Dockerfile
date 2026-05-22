# ===========================================================================
# Uplyft Backend — Railway Dockerfile with Playwright support
# ===========================================================================
# This Dockerfile installs Chromium system dependencies required for
# Playwright browser-based scraping on Railway.
#
# Build: docker build -t uplyft-backend ./backend
# Run:   docker run -p 8000:8000 --env-file .env uplyft-backend
# ===========================================================================

FROM python:3.12-slim

# Install system dependencies for Chromium (Playwright)
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Chromium runtime dependencies
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    libatspi2.0-0 \
    libwayland-client0 \
    # PDF processing
    poppler-utils \
    # General utilities
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright Chromium browser
RUN python -m playwright install chromium 2>/dev/null || echo "Playwright chromium install skipped"

# Copy application code
COPY . .

# Expose port (Railway sets $PORT)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/health || exit 1

# Start command — Railway overrides via Procfile or railway.json
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
