"""
FastAPI dependencies for authentication and authorization.
"""
from fastapi import Depends, HTTPException, status, Header
from typing import Optional
from app.services.auth_service import AuthService
import logging

logger = logging.getLogger(__name__)


async def get_api_key(authorization: Optional[str] = Header(None)) -> Optional[str]:
    """Extract API key from Authorization header."""
    if not authorization:
        return None
    
    if authorization.startswith('Bearer '):
        return authorization.replace('Bearer ', '')
    
    return None


async def get_current_user(
    api_key: Optional[str] = Depends(get_api_key)
) -> dict:
    """
    Verify API key and return user information.
    
    Raises 401 if authentication fails.
    """
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Authentication required. Please provide a valid API key."
                }
            },
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    auth_service = AuthService()
    user_info = await auth_service.verify_api_key(api_key)
    
    if not user_info:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Invalid API key"
                }
            },
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user_info


