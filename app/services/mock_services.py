"""
Mock services for ORM, database, cache, and external services.
These demonstrate the interface without actual implementations.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
import asyncio
import logging

logger = logging.getLogger(__name__)


# Mock Database Service
class DatabaseService:
    """Mock database service (ORM abstraction)."""
    
    def __init__(self):
        # In production, this would be a real database connection
        self._jobs = {}  # In-memory storage for demo
        self._job_counter = 0
    
    async def create_job(self, job_data: Dict[str, Any]) -> None:
        """Create a job record."""
        # Simulate async database write
        await asyncio.sleep(0.01)
        self._jobs[job_data['job_id']] = job_data
        logger.debug(f"Created job: {job_data['job_id']}")
    
    async def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job by ID."""
        await asyncio.sleep(0.01)
        return self._jobs.get(job_id)
    
    async def list_jobs(
        self,
        filters: Dict[str, Any],
        cursor: Optional[str],
        limit: int
    ) -> Dict[str, Any]:
        """List jobs with filters and pagination."""
        await asyncio.sleep(0.01)
        
        # Filter jobs
        filtered_jobs = list(self._jobs.values())
        
        if filters.get('status'):
            filtered_jobs = [j for j in filtered_jobs if j['status'] == filters['status']]
        if filters.get('priority'):
            filtered_jobs = [j for j in filtered_jobs if j['priority'] == filters['priority']]
        if filters.get('url'):
            url_filter = filters['url'].lower()
            filtered_jobs = [j for j in filtered_jobs if url_filter in j['url'].lower()]
        
        # Sort by created_at desc
        filtered_jobs.sort(key=lambda x: x['created_at'], reverse=True)
        
        # Pagination (simplified)
        start_idx = 0
        if cursor:
            # In production, decode cursor to get start index
            try:
                start_idx = int(cursor)
            except:
                start_idx = 0
        
        end_idx = start_idx + limit
        jobs_page = filtered_jobs[start_idx:end_idx]
        
        return {
            'jobs': jobs_page,
            'pagination': {
                'next_cursor': str(end_idx) if end_idx < len(filtered_jobs) else None,
                'has_more': end_idx < len(filtered_jobs),
                'limit': limit
            }
        }
    
    async def update_job(self, job_id: str, update_data: Dict[str, Any]) -> None:
        """Update job record."""
        await asyncio.sleep(0.01)
        if job_id in self._jobs:
            self._jobs[job_id].update(update_data)
            logger.debug(f"Updated job: {job_id}")


# Mock Cache Service
class CacheService:
    """Mock Redis cache service."""
    
    def __init__(self):
        self._cache = {}
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        await asyncio.sleep(0.001)  # Simulate network latency
        entry = self._cache.get(key)
        if entry:
            value, expiry = entry
            if datetime.utcnow() < expiry:
                return value
            else:
                del self._cache[key]
        return None
    
    async def set(self, key: str, value: Any, ttl: int = 300) -> None:
        """Set value in cache with TTL."""
        await asyncio.sleep(0.001)
        expiry = datetime.utcnow().timestamp() + ttl
        self._cache[key] = (value, datetime.fromtimestamp(expiry))
    
    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        await asyncio.sleep(0.001)
        self._cache.pop(key, None)


# Mock Elasticsearch Service
class ElasticsearchService:
    """Mock Elasticsearch service."""
    
    async def search(
        self,
        query: Dict[str, Any],
        size: int = 20,
        from_: int = 0,
        sort: Optional[List] = None
    ) -> Dict[str, Any]:
        """Execute search query."""
        await asyncio.sleep(0.05)  # Simulate search latency
        
        # Mock response
        return {
            'hits': {
                'total': {'value': 1000},
                'hits': [
                    {
                        '_id': f'doc_{i}',
                        '_score': 0.95 - (i * 0.01),
                        '_source': {
                            'url': f'https://example.com/page{i}',
                            'title': f'Example Page {i}',
                            'content': f'This is the content of page {i}',
                            'crawled_at': datetime.utcnow().isoformat(),
                            'indexed_at': datetime.utcnow().isoformat(),
                            'metadata': {
                                'domain': 'example.com',
                                'language': 'en',
                                'content_type': 'text/html'
                            }
                        }
                    }
                    for i in range(size)
                ]
            }
        }


# Mock Queue Service
class QueueService:
    """Mock message queue service (RabbitMQ/Kafka abstraction)."""
    
    async def enqueue_recrawl(
        self,
        job_id: str,
        url: str,
        priority: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Enqueue re-crawl job."""
        await asyncio.sleep(0.01)
        logger.info(f"Enqueued re-crawl job {job_id} with priority {priority}")
        # In production, this would publish to RabbitMQ/Kafka


# Mock Ranking Service
class RankingService:
    """Mock ML ranking service."""
    
    async def rank_results(
        self,
        query: str,
        results: List[Any]
    ) -> List[Any]:
        """Apply ML ranking to results."""
        await asyncio.sleep(0.01)
        # In production, this would call a ML model service
        # For now, return results as-is (already ranked by Elasticsearch)
        return results


# Mock Authentication Service
class AuthService:
    """Mock authentication service."""
    
    async def verify_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Verify API key and return user info."""
        await asyncio.sleep(0.001)
        
        # Mock API key validation
        if api_key and api_key.startswith('sk_'):
            return {
                'user_id': 'user_123',
                'tier': 'standard',
                'rate_limit': 1000
            }
        return None
    
    async def get_rate_limit(self, user_id: str) -> int:
        """Get rate limit for user."""
        await asyncio.sleep(0.001)
        # Mock: return default rate limit
        return 1000


