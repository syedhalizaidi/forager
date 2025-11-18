"""
Search service for querying indexed content.
"""
from typing import List, Optional, Dict, Any
from app.models.schemas import SearchRequest, SearchResult, SearchFilters
from app.services.cache_service import CacheService
from app.services.elasticsearch_service import ElasticsearchService
from app.services.ranking_service import RankingService
import time
import logging

logger = logging.getLogger(__name__)


class SearchService:
    """Service for handling search operations."""
    
    def __init__(
        self,
        es_service: ElasticsearchService,
        cache_service: CacheService,
        ranking_service: RankingService
    ):
        self.es_service = es_service
        self.cache_service = cache_service
        self.ranking_service = ranking_service
    
    async def search(self, request: SearchRequest) -> Dict[str, Any]:
        """
        Execute search query.
        
        Args:
            request: Search request parameters
            
        Returns:
            Dictionary with results, total count, and query time
        """
        start_time = time.time()
        
        # Generate cache key
        cache_key = self._generate_cache_key(request)
        
        # Try cache first
        cached_result = await self.cache_service.get(cache_key)
        if cached_result:
            logger.info(f"Cache hit for query: {request.q}")
            return cached_result
        
        # Build Elasticsearch query
        es_query = self._build_es_query(request)
        
        # Execute search
        try:
            es_response = await self.es_service.search(
                query=es_query,
                size=request.limit,
                from_=request.offset,
                sort=self._build_sort(request.sort)
            )
            
            # Extract results
            hits = es_response.get('hits', {}).get('hits', [])
            total = es_response.get('hits', {}).get('total', {}).get('value', 0)
            
            # Convert to SearchResult objects
            results = []
            for hit in hits:
                source = hit.get('_source', {})
                results.append(SearchResult(
                    id=hit.get('_id'),
                    url=source.get('url'),
                    title=source.get('title', ''),
                    snippet=self._generate_snippet(source, request.q),
                    relevance_score=hit.get('_score', 0.0),
                    crawled_at=source.get('crawled_at'),
                    indexed_at=source.get('indexed_at'),
                    metadata=source.get('metadata', {})
                ))
            
            # Apply ML ranking if enabled
            if len(results) > 0:
                results = await self.ranking_service.rank_results(
                    query=request.q,
                    results=results
                )
            
            query_time_ms = (time.time() - start_time) * 1000
            
            response_data = {
                'results': [r.dict() for r in results],
                'total': total,
                'query_time_ms': query_time_ms
            }
            
            # Cache the result
            await self.cache_service.set(
                cache_key,
                response_data,
                ttl=900  # 15 minutes
            )
            
            return response_data
            
        except Exception as e:
            logger.error(f"Search error: {str(e)}", exc_info=True)
            raise
    
    def _generate_cache_key(self, request: SearchRequest) -> str:
        """Generate cache key from request."""
        import hashlib
        import json
        
        key_data = {
            'q': request.q,
            'limit': request.limit,
            'offset': request.offset,
            'sort': request.sort.value,
            'filters': request.filters.dict() if request.filters else None
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return f"search:{hashlib.md5(key_str.encode()).hexdigest()}"
    
    def _build_es_query(self, request: SearchRequest) -> Dict[str, Any]:
        """Build Elasticsearch query from request."""
        # Multi-match query for text search
        query = {
            "bool": {
                "must": [
                    {
                        "multi_match": {
                            "query": request.q,
                            "fields": ["title^3", "content", "metadata.description^2"],
                            "type": "best_fields",
                            "fuzziness": "AUTO"
                        }
                    }
                ],
                "filter": []
            }
        }
        
        # Add filters
        if request.filters:
            filters = request.filters
            bool_filters = query["bool"]["filter"]
            
            if filters.domain:
                bool_filters.append({"term": {"metadata.domain": filters.domain}})
            
            if filters.date_from or filters.date_to:
                date_range = {}
                if filters.date_from:
                    date_range["gte"] = filters.date_from.isoformat()
                if filters.date_to:
                    date_range["lte"] = filters.date_to.isoformat()
                bool_filters.append({"range": {"crawled_at": date_range}})
            
            if filters.language:
                bool_filters.append({"term": {"metadata.language": filters.language}})
            
            if filters.content_type:
                bool_filters.append({"term": {"metadata.content_type": filters.content_type}})
        
        return {"query": query}
    
    def _build_sort(self, sort_order: str) -> List[Dict[str, Any]]:
        """Build sort clause for Elasticsearch."""
        if sort_order == "relevance":
            return ["_score"]
        elif sort_order == "date_desc":
            return [{"crawled_at": "desc"}]
        elif sort_order == "date_asc":
            return [{"crawled_at": "asc"}]
        return ["_score"]
    
    def _generate_snippet(self, source: Dict[str, Any], query: str) -> str:
        """Generate snippet from content highlighting query terms."""
        # In production, use Elasticsearch highlighting
        content = source.get('content', '')
        title = source.get('title', '')
        
        # Simple snippet generation (in production, use ES highlighting)
        if query.lower() in content.lower():
            idx = content.lower().find(query.lower())
            start = max(0, idx - 100)
            end = min(len(content), idx + len(query) + 100)
            snippet = content[start:end]
            if start > 0:
                snippet = "..." + snippet
            if end < len(content):
                snippet = snippet + "..."
            return snippet
        
        # Fallback to title or first 200 chars
        if title:
            return title
        return content[:200] + "..." if len(content) > 200 else content


