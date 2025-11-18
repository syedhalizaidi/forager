"""
Authentication service abstraction.
In production, this would be a real authentication service.
For this design, we use the mock implementation.
"""
from app.services.mock_services import AuthService

__all__ = ['AuthService']


