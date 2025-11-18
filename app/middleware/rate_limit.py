"""
Rate limiting middleware.
"""
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from app.services.auth_service import AuthService
from app.services.cache_service import CacheService
from app.config import settings
import time
import logging

logger = logging.getLogger(__name__)


async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware."""
    if not settings.RATE_LIMIT_ENABLED:
        return await call_next(request)
    
    # Skip rate limiting for health checks
    if request.url.path in ['/health', '/']:
        return await call_next(request)
    
    # Extract API key from header
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        # Allow request to proceed, auth will be checked in route
        return await call_next(request)
    
    api_key = auth_header.replace('Bearer ', '')
    
    # Get user info (in production, cache this)
    auth_service = AuthService()
    user_info = await auth_service.verify_api_key(api_key)
    
    if not user_info:
        return await call_next(request)
    
    user_id = user_info.get('user_id')
    rate_limit = user_info.get('rate_limit', settings.DEFAULT_RATE_LIMIT)
    
    # Check rate limit using sliding window
    cache_service = CacheService()
    window_key = f"rate_limit:{user_id}:{int(time.time() / 60)}"
    
    current_count = await cache_service.get(window_key) or 0
    
    if current_count >= rate_limit:
        response = Response(
            content='{"success": false, "error": {"code": "RATE_LIMIT_EXCEEDED", "message": "Rate limit exceeded"}}',
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            media_type="application/json"
        )
        response.headers["X-RateLimit-Limit"] = str(rate_limit)
        response.headers["X-RateLimit-Remaining"] = "0"
        response.headers["X-RateLimit-Reset"] = str(int(time.time() / 60) * 60 + 60)
        response.headers["Retry-After"] = "60"
        return response
    
    # Increment counter
    await cache_service.set(window_key, current_count + 1, ttl=60)
    
    # Add headers to response
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(rate_limit)
    response.headers["X-RateLimit-Remaining"] = str(rate_limit - current_count - 1)
    response.headers["X-RateLimit-Reset"] = str(int(time.time() / 60) * 60 + 60)
    
    return response


