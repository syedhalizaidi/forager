"""
Database service abstraction.
In production, this would be a real database service.
For this design, we use the mock implementation.
"""
from app.services.mock_services import DatabaseService

__all__ = ['DatabaseService']


