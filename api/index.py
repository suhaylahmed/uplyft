"""
Vercel Serverless Function Entrypoint for ResumeX Backend

This file serves as the entrypoint for Vercel deployment.
It imports and exposes the FastAPI application from the backend module.

Vercel Configuration:
- Runtime: Python 3.9+
- Entrypoint: api/index.py
- Requirements: requirements.txt (at root level)
"""

import sys
import os

# Add the backend directory to Python path
# This allows importing from backend/app
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
backend_dir = os.path.join(parent_dir, 'backend')

if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Import models BEFORE importing the app to ensure SQLAlchemy metadata is populated
# This is critical for init_db() to create all tables on startup
from app.db import models

# Now import the FastAPI app from backend
from app.main import app

# Expose the app for Vercel
# Vercel will look for an 'app' variable
__all__ = ['app']
