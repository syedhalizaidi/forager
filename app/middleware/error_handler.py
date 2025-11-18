"""
Error handling middleware.
"""
from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import logging
import uuid

logger = logging.getLogger(__name__)


async def error_handler_middleware(request: Request, call_next):
    """Global error handling middleware."""
    request_id = str(uuid.uuid4())
    
    try:
        response = await call_next(request)
        return response
    except Exception as e:
        logger.error(f"Unhandled error [Request ID: {request_id}]: {str(e)}", exc_info=True)
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An internal error occurred",
                    "details": {
                        "request_id": request_id
                    }
                },
                "meta": {
                    "request_id": request_id,
                    "timestamp": None  # Would be set in production
                }
            }
        )


