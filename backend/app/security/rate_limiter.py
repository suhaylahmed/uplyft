# app/security/rate_limiter.py
from slowapi import Limiter
from slowapi.util import get_remote_address

def rate_limit_key_func(request):
    """
    Prefer authenticated user_id if present, else fallback to IP.
    Expect upstream auth dependency to attach request.state.user_id when available.
    """
    user_id = getattr(getattr(request, "state", None), "user_id", None)
    return f"user:{user_id}" if user_id else get_remote_address(request)

limiter = Limiter(key_func=rate_limit_key_func)