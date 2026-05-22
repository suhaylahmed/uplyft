"""
Database configuration and connection management
"""
import os
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.config import get_settings

settings = get_settings()

# Determine database URL
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    # Check if running in Vercel serverless environment
    if os.getenv("VERCEL") == "1":
        # Use /tmp for SQLite in serverless (only writable directory)
        sqlite_path = "/tmp/app.db"
        DATABASE_URL = f"sqlite:///{sqlite_path}"
    else:
        # Default to SQLite for local development
        sqlite_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "app.db")
        os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
        DATABASE_URL = f"sqlite:///{sqlite_path}"

# Create engine with appropriate configuration for SQLite or PostgreSQL
if DATABASE_URL.startswith("sqlite"):
    # SQLite-specific configuration for async compatibility
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,  # Set to True for SQL debugging
    )
else:
    # PostgreSQL configuration
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,  # Verify connections before using
        pool_size=5,
        max_overflow=10,
        echo=False,
    )

# Create sessionmaker
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency for getting database sessions.
    Use this in FastAPI route dependencies.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Initialize the database by creating all tables.
    Called on application startup.
    """
    # Import models here to ensure they're registered with Base.metadata
    # This is especially important for Vercel where imports may be lazy
    from app.db import models
    Base.metadata.create_all(bind=engine)


def close_db() -> None:
    """
    Close database connections.
    Called on application shutdown.
    """
    engine.dispose()