"""
Structured audit logging for security events.

This module provides a separate audit log for security-relevant events,
distinct from application logs. Audit logs are structured as JSON and
correlated with request IDs.

Events logged:
- Authentication success/failure
- File uploads
- Job scrape URL validation failures
- Design-transfer job creation/access
- Rate limit triggers
- Ownership violations
"""

import json
import logging
import os
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from fastapi import Request


class AuditEventType(str, Enum):
    """Types of security audit events."""
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    LOGOUT = "logout"
    REGISTER = "register"
    FILE_UPLOAD = "file_upload"
    FILE_UPLOAD_REJECTED = "file_upload_rejected"
    URL_VALIDATION_FAILURE = "url_validation_failure"
    RATE_LIMIT_TRIGGERED = "rate_limit_triggered"
    OWNERSHIP_VIOLATION = "ownership_violation"
    DESIGN_TRANSFER_CREATED = "design_transfer_created"
    DESIGN_TRANSFER_ACCESS = "design_transfer_access"
    CONFIG_ERROR = "config_error"


class AuditLogger:
    """
    Security audit logger that outputs structured JSON events.
    
    Does NOT log:
    - PII (resume content, personal details)
    - Authentication tokens/passwords
    - Full request bodies
    
    DOES log:
    - Event type and timestamp
    - User ID (if authenticated)
    - IP address
    - Request ID (for correlation)
    - Resource types and IDs
    - Outcomes (success/failure)
    """

    def __init__(self):
        self.logger = logging.getLogger("audit")
        self._setup_logger()

    def _setup_logger(self):
        """Configure the audit logger."""
        self.logger.setLevel(logging.INFO)
        
        # Prevent propagation to parent loggers (keep audit log separate)
        self.logger.propagate = False
        
        # Remove existing handlers to avoid duplicates
        self.logger.handlers = []
        
        # Console handler (or file handler if configured)
        handler = logging.StreamHandler()
        handler.setLevel(logging.INFO)
        
        # Simple formatter - the message will be JSON
        formatter = logging.Formatter('%(message)s')
        handler.setFormatter(formatter)
        
        self.logger.addHandler(handler)

    def _get_client_ip(self, request: Optional[Request]) -> str:
        """Extract client IP from request."""
        if not request:
            return "unknown"
        
        # Check for forwarded headers (when behind proxy)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"

    def _get_request_id(self, request: Optional[Request]) -> str:
        """Extract request ID from request state."""
        if not request:
            return "unknown"
        return getattr(request.state, "request_id", "unknown")

    def log(
        self,
        event_type: AuditEventType,
        request: Optional[Request] = None,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        outcome: str = "success",
        details: Optional[Dict[str, Any]] = None,
    ):
        """
        Log a security audit event.
        
        Args:
            event_type: Type of security event
            request: FastAPI request object (for IP, request ID)
            user_id: Authenticated user ID (if applicable)
            resource_type: Type of resource accessed (e.g., "resume", "job")
            resource_id: ID of the resource
            outcome: "success", "failure", "blocked"
            details: Additional non-sensitive details
        """
        event = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": event_type.value,
            "request_id": self._get_request_id(request),
            "user_id": user_id or "anonymous",
            "client_ip": self._get_client_ip(request),
            "resource_type": resource_type,
            "resource_id": resource_id,
            "outcome": outcome,
            "details": details or {},
        }
        
        self.logger.info(json.dumps(event))

    # Convenience methods for common events

    def log_login_success(
        self,
        request: Request,
        user_id: str,
        auth_method: str = "password"
    ):
        """Log successful login."""
        self.log(
            AuditEventType.LOGIN_SUCCESS,
            request=request,
            user_id=user_id,
            outcome="success",
            details={"auth_method": auth_method}
        )

    def log_login_failure(
        self,
        request: Request,
        email: str,
        reason: str
    ):
        """Log failed login attempt."""
        self.log(
            AuditEventType.LOGIN_FAILURE,
            request=request,
            outcome="failure",
            details={"email_prefix": email[:3] + "***", "reason": reason}
        )

    def log_file_upload(
        self,
        request: Request,
        user_id: str,
        filename: str,
        file_size: int,
        mime_type: str,
        outcome: str = "success"
    ):
        """Log file upload (without file content)."""
        self.log(
            AuditEventType.FILE_UPLOAD,
            request=request,
            user_id=user_id,
            outcome=outcome,
            details={
                "filename": filename,
                "file_size_bytes": file_size,
                "mime_type": mime_type,
            }
        )

    def log_url_validation_failure(
        self,
        request: Request,
        url: str,
        reason: str,
        user_id: Optional[str] = None
    ):
        """Log job URL validation failure (SSRF protection)."""
        self.log(
            AuditEventType.URL_VALIDATION_FAILURE,
            request=request,
            user_id=user_id,
            outcome="blocked",
            details={
                "url_domain": url.split("/")[2] if "/" in url else "invalid",
                "reason": reason,
            }
        )

    def log_rate_limit_triggered(
        self,
        request: Request,
        endpoint: str,
        limit: str,
        user_id: Optional[str] = None
    ):
        """Log rate limit violation."""
        self.log(
            AuditEventType.RATE_LIMIT_TRIGGERED,
            request=request,
            user_id=user_id,
            outcome="blocked",
            details={"endpoint": endpoint, "limit": limit}
        )

    def log_ownership_violation(
        self,
        request: Request,
        user_id: str,
        resource_type: str,
        resource_id: str
    ):
        """Log IDOR/ownership violation attempt."""
        self.log(
            AuditEventType.OWNERSHIP_VIOLATION,
            request=request,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome="blocked",
            details={"violation_type": "unauthorized_access_attempt"}
        )

    def log_design_transfer_created(
        self,
        request: Request,
        user_id: str,
        job_id: str
    ):
        """Log design transfer job creation."""
        self.log(
            AuditEventType.DESIGN_TRANSFER_CREATED,
            request=request,
            user_id=user_id,
            resource_type="design_transfer_job",
            resource_id=job_id,
            outcome="success",
        )


# Singleton instance
audit_logger = AuditLogger()
