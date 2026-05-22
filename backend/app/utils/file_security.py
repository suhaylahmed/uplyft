"""
File upload security utilities.

Provides:
- File size limits
- MIME type allowlisting
- Magic byte validation
- Path traversal prevention
- Safe temporary file handling
- Virus scanning hook (optional)
- Quarantine directory support
"""

import os
import re
import tempfile
import logging
import secrets
import unicodedata
from typing import Optional, Tuple, Callable
from pathlib import Path

from fastapi import HTTPException, UploadFile

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────────────────────

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

# Allowed MIME types and their magic bytes
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/png",
    "image/jpeg",
}

# Feature flag for virus scanning
ENABLE_UPLOAD_SCAN = os.getenv("ENABLE_UPLOAD_SCAN", "false").lower() == "true"

# Quarantine directory (for staging uploads before validation)
QUARANTINE_DIR = Path(tempfile.gettempdir()) / "resumex_quarantine"

# Ensure quarantine directory exists
QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)

# Magic byte signatures: (offset, bytes)
MAGIC_BYTES: dict[str, Tuple[int, bytes]] = {
    "application/pdf": (0, b"%PDF"),
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": (0, b"\x50\x4B\x03\x04"),
    "image/png": (0, b"\x89PNG"),
    "image/jpeg": (0, b"\xFF\xD8\xFF"),
}

# Filename safety pattern — only alphanumerics, dots, dashes, underscores, spaces
SAFE_FILENAME_RE = re.compile(r'^[a-zA-Z0-9_\-. ]+$')


# ── Helpers ────────────────────────────────────────────────────────────────────

def sanitize_filename(filename: str) -> str:
    """
    Sanitize an uploaded filename to prevent path traversal.

    - Strips directory components (os.path.basename)
    - Rejects filenames containing '..'
    - Replaces unsafe characters with underscores
    - Limits length to 255 characters
    """
    if not filename:
        return "upload"

    # Strip directory components
    basename = os.path.basename(filename)

    # Reject path traversal attempts
    if ".." in basename:
        raise HTTPException(status_code=400, detail="Invalid filename: path traversal detected")

    # Replace unsafe characters
    safe = re.sub(r'[^\w\-. ]', '_', basename)

    # Limit length
    safe = safe[:255]

    if not safe or safe in (".", ".."):
        return "upload"

    return safe


def validate_mime_type(content_type: Optional[str], allowed: set = ALLOWED_MIME_TYPES) -> str:
    """
    Validate that the declared MIME type is in the allowlist.
    Returns the validated MIME type or raises HTTP 400.
    """
    if not content_type:
        raise HTTPException(status_code=400, detail="Missing content type for uploaded file")

    # Strip parameters (e.g. 'application/pdf; charset=utf-8' → 'application/pdf')
    mime = content_type.split(";")[0].strip().lower()

    if mime not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{mime}' is not allowed. Allowed types: {', '.join(sorted(allowed))}"
        )
    return mime


def validate_magic_bytes(data: bytes, declared_mime: str) -> None:
    """
    Validate that the file's magic bytes match the declared MIME type.
    Raises HTTP 400 if the file content does not match.
    """
    if declared_mime not in MAGIC_BYTES:
        # No magic byte check defined for this type — skip
        return

    offset, expected = MAGIC_BYTES[declared_mime]
    actual = data[offset: offset + len(expected)]

    if actual != expected:
        raise HTTPException(
            status_code=400,
            detail="File content does not match the declared file type (magic byte mismatch)"
        )


def validate_file_size(data: bytes, max_size: int = MAX_FILE_SIZE) -> None:
    """Raise HTTP 413 if the file exceeds the maximum allowed size."""
    if len(data) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum allowed size is {max_size // (1024 * 1024)} MB"
        )


async def read_and_validate_upload(
    upload: UploadFile,
    allowed_mime_types: set = ALLOWED_MIME_TYPES,
    max_size: int = MAX_FILE_SIZE,
) -> Tuple[bytes, str, str]:
    """
    Read an UploadFile and perform all security validations.

    Returns:
        (file_bytes, validated_mime_type, safe_filename)

    Raises:
        HTTPException on any validation failure.
    """
    # 1. Validate declared MIME type
    mime = validate_mime_type(upload.content_type, allowed_mime_types)

    # 2. Sanitize filename
    safe_name = sanitize_filename(upload.filename or "upload")

    # 3. Read file content (with size limit enforced during read)
    try:
        data = await upload.read(max_size + 1)  # Read one extra byte to detect oversize
    except Exception as exc:
        logger.error("Failed to read uploaded file: %s", type(exc).__name__)
        raise HTTPException(status_code=400, detail="Failed to read uploaded file")

    # 4. Enforce size limit
    validate_file_size(data, max_size)

    # 5. Validate magic bytes
    validate_magic_bytes(data, mime)

    return data, mime, safe_name


def safe_temp_file(data: bytes, suffix: str = "") -> str:
    """
    Write bytes to a secure temporary file and return its path.
    The caller is responsible for deleting the file after use.

    Use with try/finally:
        path = safe_temp_file(data, suffix=".pdf")
        try:
            process(path)
        finally:
            os.unlink(path)
    """
    fd, path = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
    except Exception:
        os.close(fd)
        try:
            os.unlink(path)
        except OSError:
            pass
        raise
    return path


def generate_safe_filename(original_filename: str) -> str:
    """
    Generate a cryptographically random server-side filename.
    This prevents information disclosure and filename-based attacks.
    
    Returns:
        A safe filename like "a1b2c3d4.pdf" with original extension preserved
    """
    # Extract safe extension
    safe_name = sanitize_filename(original_filename)
    _, ext = os.path.splitext(safe_name)
    
    # Generate random name (16 hex chars = 64 bits of entropy)
    random_name = secrets.token_hex(16)
    
    # Limit extension length and sanitize
    if ext:
        ext = re.sub(r'[^.a-zA-Z0-9]', '', ext)[:10]
    
    return f"{random_name}{ext}"


def is_encrypted_pdf(data: bytes) -> bool:
    """
    Check if a PDF file is encrypted.
    
    Encrypted PDFs have /Encrypt dictionary in their header/trailer.
    """
    if len(data) < 100:
        return False
    
    # Check for encryption markers in first 8KB (PDF metadata is usually near start)
    header = data[:8192].decode('latin-1', errors='ignore')
    
    # Look for encryption marker
    return '/Encrypt' in header or '/encrypt' in header.lower()


def is_svg(data: bytes) -> bool:
    """Check if file data is an SVG (which we reject for security)."""
    try:
        header = data[:200].decode('utf-8', errors='ignore').lower()
        return '<svg' in header or '<?xml' in header
    except:
        return False


class VirusScanner:
    """
    Interface for virus scanning uploads.
    
    This is a hook interface - if ENABLE_UPLOAD_SCAN is True,
    it will attempt to use ClamAV (clamd) if available.
    
    In production, integrate with:
    - ClamAV daemon (local)
    - Cloud scanning services (AWS GuardDuty, etc.)
    """
    
    @staticmethod
    def scan(data: bytes, filename: str) -> Tuple[bool, Optional[str]]:
        """
        Scan file data for malware.
        
        Returns:
            (is_clean, reason_if_infected)
            is_clean: True if file passed scan or scanning disabled
            reason_if_infected: Description if infected, None if clean
        """
        if not ENABLE_UPLOAD_SCAN:
            return True, None
        
        # Try ClamAV clamd socket if available
        try:
            import clamd
            cd = clamd.ClamdUnixSocket()
            result = cd.scan_stream(data)
            
            if result and 'stream' in result:
                virus_name = result['stream']
                logger.warning("Malware detected in upload: %s", virus_name)
                return False, f"Malware detected: {virus_name}"
            
            return True, None
            
        except ImportError:
            logger.debug("ClamAV not installed (python-clamd missing)")
            return True, None
        except Exception as e:
            logger.warning("Virus scanning failed: %s", type(e).__name__)
            # Fail open (allow) but log - production should fail closed
            return True, None


# Global scanner instance
virus_scanner = VirusScanner()


async def read_and_validate_upload_secure(
    upload: UploadFile,
    allowed_mime_types: set = ALLOWED_MIME_TYPES,
    max_size: int = MAX_FILE_SIZE,
    scan_for_virus: bool = True,
) -> Tuple[bytes, str, str]:
    """
    Enhanced version of read_and_validate_upload with additional security checks.
    
    Additional checks:
    - Rejects SVG files
    - Detects encrypted PDFs (optional)
    - Virus scanning hook (if enabled)
    - Returns server-safe random filename
    
    Returns:
        (file_bytes, validated_mime_type, safe_server_filename)
    """
    # 1. Basic validation
    mime = validate_mime_type(upload.content_type, allowed_mime_types)
    
    # 2. Generate safe server filename early (don't use original)
    server_filename = generate_safe_filename(upload.filename or "upload")
    
    # 3. Read file content with size limit
    try:
        data = await upload.read(max_size + 1)
    except Exception as exc:
        logger.error("Failed to read uploaded file: %s", type(exc).__name__)
        raise HTTPException(status_code=400, detail="Failed to read uploaded file")
    
    # 4. Enforce size limit
    validate_file_size(data, max_size)
    
    # 5. Validate magic bytes
    validate_magic_bytes(data, mime)
    
    # 6. Reject SVG (even if disguised as allowed type)
    if is_svg(data):
        logger.warning("SVG file rejected (filename: %s)", upload.filename)
        raise HTTPException(status_code=400, detail="SVG files are not allowed for security reasons")
    
    # 7. Detect encrypted PDFs
    if mime == "application/pdf" and is_encrypted_pdf(data):
        logger.warning("Encrypted PDF rejected (filename: %s)", upload.filename)
        raise HTTPException(status_code=400, detail="Encrypted PDF files are not allowed")
    
    # 8. Virus scanning (if enabled)
    if scan_for_virus and ENABLE_UPLOAD_SCAN:
        is_clean, reason = virus_scanner.scan(data, upload.filename or "unknown")
        if not is_clean:
            logger.warning("Upload rejected by virus scan: %s", reason)
            raise HTTPException(status_code=400, detail="File failed security scan")
    
    return data, mime, server_filename
