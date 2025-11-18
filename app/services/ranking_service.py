"""
Ranking service abstraction.
In production, this would be a real ML ranking service.
For this design, we use the mock implementation.
"""
from app.services.mock_services import RankingService

__all__ = ['RankingService']


