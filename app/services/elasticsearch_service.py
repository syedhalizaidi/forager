"""
Elasticsearch service abstraction.
In production, this would be a real Elasticsearch client.
For this design, we use the mock implementation.
"""
from app.services.mock_services import ElasticsearchService

__all__ = ['ElasticsearchService']


