# Resumex Backend

FastAPI backend for the Resumex AI-powered resume platform.

## Quick Start

### 1. Environment Setup

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your API keys
# Required: OPENAI_API_KEY
# Recommended: GOOGLE_CLIENT_ID (for OAuth), RAPIDAPI_KEY (for job search)
```

### 2. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Run the Server

```bash
# Development
uvicorn app.main:app --reload

# Production
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 4. Verify Installation

```bash
# Health check
curl http://localhost:8000/health

# API docs
curl http://localhost:8000/docs
```

## Environment Variables

See [`.env.example`](.env.example) for all available options. Key variables:

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ Yes | OpenAI API key for LLM features |
| `GOOGLE_CLIENT_ID` | ⚠️ Prod | Google OAuth client ID |
| `SECRET_KEY` | ⚠️ Prod | Session signing key (32+ chars) |
| `DATABASE_URL` | ❌ No | Defaults to SQLite |
| `CORS_ORIGINS` | ❌ No | Defaults to localhost |
| `ENVIRONMENT` | ❌ No | `development` (default) or `production` |

## Security Hardening

This backend includes enterprise-grade security hardening. See [SECURITY_HARDENING.md](SECURITY_HARDENING.md) for details.

### Key Security Features

- **Per-endpoint rate limiting** - Prevents abuse of expensive endpoints
- **Security headers** - CSP, HSTS, X-Frame-Options, etc.
- **Strict input validation** - Pydantic with max lengths and constraints
- **AuthZ ownership checks** - Prevents IDOR vulnerabilities
- **File upload security** - Virus scanning, SVG blocking, encrypted PDF detection
- **PII redaction** - Automatic redaction before sending to LLMs
- **Audit logging** - Structured security event logging

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run security tests only
python -m pytest tests/test_security.py -v

# Run with coverage
python -m pytest tests/ --cov=app --cov-report=term-missing
```

## Deployment

### Vercel + Supabase

1. Set environment variables in Vercel dashboard
2. Connect to Supabase PostgreSQL database
3. Deploy!

### Production Checklist

- [ ] Set `ENVIRONMENT=production`
- [ ] Generate strong `SECRET_KEY`
- [ ] Set explicit `CORS_ORIGINS` (no wildcards)
- [ ] Use PostgreSQL database (not SQLite)
- [ ] Enable audit logging
- [ ] Review [SECURITY_HARDENING.md](SECURITY_HARDENING.md)

## API Documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Project Structure

```
app/
├── main.py              # FastAPI app entry point
├── config.py            # Configuration & validation
├── db/                  # Database models & CRUD
├── routes/              # API route handlers
├── schemas/             # Pydantic models
├── services/            # Business logic
└── utils/               # Security utilities
    ├── authz.py         # Authorization/ownership
    ├── audit_logger.py  # Security audit logging
    ├── file_security.py # File upload security
    ├── logging_config.py # Safe logging
    └── pii_redactor.py # PII redaction
```

## License

Private - Resumex Project
