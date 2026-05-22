import logging
from app.config import get_settings

logger = logging.getLogger(__name__)


def _client():
    from supabase import create_client
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set")
    return create_client(settings.supabase_url, settings.supabase_service_key)


def upload_resume(storage_path: str, file_bytes: bytes, content_type: str) -> str:
    """Upload bytes to Supabase Storage. Returns the storage path."""
    settings = get_settings()
    client = _client()
    client.storage.from_(settings.supabase_bucket).upload(
        path=storage_path,
        file=file_bytes,
        file_options={"content-type": content_type, "upsert": "true"},
    )
    return storage_path


def get_signed_url(storage_path: str, expires_in: int = 3600) -> str:
    """Generate a signed download URL valid for `expires_in` seconds."""
    settings = get_settings()
    client = _client()
    result = client.storage.from_(settings.supabase_bucket).create_signed_url(
        path=storage_path,
        expires_in=expires_in,
    )
    return result["signedURL"]


def delete_file(storage_path: str) -> None:
    """Remove a file from storage (best-effort, non-fatal)."""
    try:
        settings = get_settings()
        _client().storage.from_(settings.supabase_bucket).remove([storage_path])
    except Exception as e:
        logger.warning("Failed to delete %s from storage: %s", storage_path, e)
