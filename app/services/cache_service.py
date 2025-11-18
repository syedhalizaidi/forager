"""
Cache service abstraction.
In production, this would be a real Redis cache service.
For this design, we use the mock implementation.
"""
from app.services.mock_services import CacheService

__all__ = ['CacheService']


