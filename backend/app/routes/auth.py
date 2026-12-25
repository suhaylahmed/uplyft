"""
Authentication routes for Google OAuth
"""
import logging
import os
import secrets
import traceback
import uuid
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Header, Request, status
from pydantic import BaseModel
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.db.database import get_db
from app.db import models
from app.db.crud import UserCRUD, SessionCRUD
from app.services.entitlement_service import EntitlementService

logger = logging.getLogger(__name__)
router = APIRouter()

# Handlers here are plain `def` on purpose: they do blocking DB/HTTP work, so
# FastAPI must run them in its threadpool instead of stalling the event loop.

# Dependency functions for use in other routes
def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> Optional[models.User]:
    """Get current user from authorization header (returns None if not authenticated)"""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    
    token = authorization.replace("Bearer ", "")
    session = SessionCRUD.get_by_token(db, token)
    
    if not session:
        return None

    user = session.user
    if not user:
        return None

    return EntitlementService.refresh_user_state(db, user)


def require_user(user: Optional[models.User] = Depends(get_current_user)) -> models.User:
    """Require authenticated user - raises 401 if not authenticated"""
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# Export for other modules
__all__ = ['router', 'get_current_user', 'require_user']

# Get env vars
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
SESSION_EXPIRE_DAYS = int(os.environ.get("SESSION_EXPIRE_DAYS", "7"))


class GoogleAuthRequest(BaseModel):
    """Simple request with just the Google credential token"""
    credential: str


class AuthResponse(BaseModel):
    """Auth response with token and user info"""
    ok: bool = True
    token: str
    email: str
    name: str
    picture: Optional[str] = None
    sub: Optional[str] = None
    credits: int = 0
    subscription_tier: str = "free"
    billing_cycle: Optional[str] = None
    paid_access: bool = False
    plan_expires_at: Optional[str] = None
    pack_credits_balance: int = 0
    message: str = "Authentication successful"


def create_session(db: Session, user_id: str) -> str:
    """Create a new session token"""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(days=SESSION_EXPIRE_DAYS)
    
    SessionCRUD.create(
        db=db,
        user_id=user_id,
        token=token,
        expires_at=expires_at,
        device_info=None,
        ip_address=None
    )
    return token


@router.post("/google", response_model=AuthResponse)
def google_auth(auth_data: GoogleAuthRequest, db: Session = Depends(get_db)):
    """
    Verify Google OAuth credential and authenticate user.
    Expects JSON body: { "credential": "<GOOGLE_ID_TOKEN>" }
    """
    logger.info("Google login request received")
    
    credential = auth_data.credential
    
    if not credential:
        raise HTTPException(status_code=400, detail="Missing credential")
    
    # ── Step 1: Verify the Google ID token ─────────────────────────────────
    email = None
    name = None
    picture = None
    sub = None
    
    try:
        if GOOGLE_CLIENT_ID and GOOGLE_CLIENT_ID != 'YOUR_GOOGLE_CLIENT_ID_HERE':
            logger.info("Step 1: Token verification started (client_id configured)")
            try:
                idinfo = id_token.verify_oauth2_token(
                    credential,
                    google_requests.Request(),
                    GOOGLE_CLIENT_ID,
                    clock_skew_in_seconds=10,
                )
                
                # Verify issuer
                if idinfo.get('iss') not in ['accounts.google.com', 'https://accounts.google.com']:
                    raise ValueError('Invalid token issuer')
                
                email = idinfo.get('email')
                name = idinfo.get('name') or email or "User"
                picture = idinfo.get('picture')
                sub = idinfo.get('sub')
                logger.info("Step 1 SUCCESS: Token verified for email=%s, sub=%s", email, sub)
                
            except ValueError as ve:
                logger.warning("Token verification failed (ValueError): %s", ve)
                raise HTTPException(status_code=401, detail="Invalid credential")
            except Exception as verify_error:
                logger.warning("Token verification failed: %s", verify_error)
                raise HTTPException(status_code=401, detail="Invalid credential")
        else:
            logger.error("GOOGLE_CLIENT_ID is not configured — authentication is unavailable")
            raise HTTPException(
                status_code=503,
                detail="Authentication is not configured on this server"
            )
        
        if not email:
            logger.warning("Step 1 FAILED: No email found in token")
            raise HTTPException(status_code=400, detail="No email in token")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Step 1 UNEXPECTED ERROR: %s\n%s", e, traceback.format_exc())
        raise HTTPException(status_code=401, detail="Token verification failed")
    
    # ── Step 2: Look up or create user ─────────────────────────────────────
    user = None
    try:
        logger.info("Step 2: DB user lookup for email=%s", email)
        user = UserCRUD.get_by_email(db, email)
        
        if user:
            logger.info("Step 2 SUCCESS: Existing user found id=%s", user.id)
        else:
            logger.info("Step 2: No existing user, will create new user")
    except SQLAlchemyError as db_err:
        logger.error("Step 2 DB ERROR during user lookup: %s\n%s", db_err, traceback.format_exc())
        raise HTTPException(status_code=500, detail="Database error during user lookup")
    except Exception as e:
        logger.error("Step 2 UNEXPECTED ERROR during user lookup: %s\n%s", e, traceback.format_exc())
        raise HTTPException(status_code=500, detail="Error looking up user")
    
    # ── Step 3: Create user if not exists ──────────────────────────────────
    if not user:
        try:
            logger.info("Step 3: Creating new user email=%s", email)
            user_id = str(uuid.uuid4())
            user = models.User(
                id=user_id,
                email=email,
                name=name or "User",
                picture=picture,
                auth_provider=models.AuthProvider.GOOGLE,
                google_id=sub,
                is_verified=True,
                is_active=True,
                free_status_started_at=datetime.utcnow(),
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            logger.info("Step 3 SUCCESS: User created id=%s", user.id)
            
            # Initialize user streak (non-critical)
            try:
                streak = models.UserStreak(user_id=user.id)
                db.add(streak)
                db.commit()
                logger.info("Step 3: User streak initialized")
            except Exception as streak_err:
                logger.warning("Non-critical: Error creating streak: %s", streak_err)
                db.rollback()
                
        except SQLAlchemyError as db_err:
            db.rollback()
            error_msg = str(db_err)
            logger.error("Step 3 DB ERROR creating user: %s\n%s", error_msg, traceback.format_exc())
            
            # Check if it's a unique constraint violation (race condition)
            if "unique" in error_msg.lower() or "duplicate" in error_msg.lower():
                logger.info("Step 3: User likely created by concurrent request, retrying lookup")
                try:
                    user = UserCRUD.get_by_email(db, email)
                    if user:
                        logger.info("Step 3 RECOVERED: Found user on retry id=%s", user.id)
                    else:
                        raise HTTPException(status_code=500, detail="User creation failed")
                except HTTPException:
                    raise
                except Exception:
                    raise HTTPException(status_code=500, detail="User creation failed")
            else:
                raise HTTPException(status_code=500, detail="Database error during user creation")
        except Exception as e:
            db.rollback()
            logger.error("Step 3 UNEXPECTED ERROR creating user: %s\n%s", e, traceback.format_exc())
            raise HTTPException(status_code=500, detail="Error creating user account")
    else:
        # Update last login for existing user
        try:
            logger.info("Step 3: Updating last login for user id=%s", user.id)
            UserCRUD.update_last_login(db, user)
        except Exception as e:
            logger.warning("Non-critical: Error updating last login: %s", e)
            # Don't fail auth over a timestamp update
    
    # ── Step 4: Create session token ───────────────────────────────────────
    session_token = None
    try:
        logger.info("Step 4: Creating session for user id=%s", user.id)
        session_token = create_session(db, user.id)
        logger.info("Step 4 SUCCESS: Session created")
    except SQLAlchemyError as db_err:
        logger.error("Step 4 DB ERROR creating session: %s\n%s", db_err, traceback.format_exc())
        raise HTTPException(status_code=500, detail="Database error during session creation")
    except Exception as e:
        logger.error("Step 4 UNEXPECTED ERROR creating session: %s\n%s", e, traceback.format_exc())
        raise HTTPException(status_code=500, detail="Error creating session")
    
    # ── Step 5: Build and return response ──────────────────────────────────
    try:
        logger.info("Step 5: Building auth response")
        response = AuthResponse(
            ok=True,
            token=session_token,
            email=user.email,
            name=user.name or "User",
            picture=user.picture,
            sub=sub,
            credits=user.ai_credits or 0,
            subscription_tier=user.subscription_tier or "free",
            billing_cycle=user.billing_cycle,
            paid_access=EntitlementService.has_paid_access(user),
            plan_expires_at=user.plan_expires_at.isoformat() if user.plan_expires_at else None,
            pack_credits_balance=user.pack_credits_balance or 0,
            message="Authentication successful"
        )
        logger.info("Step 5 SUCCESS: Auth complete for email=%s", user.email)
        return response
    except Exception as e:
        logger.error("Step 5 ERROR building response: %s\n%s", e, traceback.format_exc())
        raise HTTPException(status_code=500, detail="Error building auth response")


@router.get("/me")
def me_endpoint(current_user: models.User = Depends(require_user)):
    """Get current authenticated user"""
    return EntitlementService.build_user_state_payload(current_user)


@router.post("/logout")
def logout(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    """Logout user by invalidating session"""
    if authorization and authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "")
        SessionCRUD.delete_by_token(db, token)
    
    return {"ok": True, "message": "Logged out successfully"}
