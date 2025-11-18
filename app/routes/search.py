"""
Search API routes.
"""
from fastapi import APIRouter, Query, HTTPException, status, Depends
from typing import Optional
from app.models.schemas import (
    SearchRequest,
    SearchResponse,
    APIResponse,
    ErrorDetail,
    SortOrder
)
from app.services.search_service import SearchService
from app.services.elasticsearch_service import ElasticsearchService
from app.services.cache_service import CacheService
from app.services.ranking_service import RankingService
from app.services.auth_service import AuthService
from app.dependencies import get_current_user
import uuid
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


# Dependency injection for services
def get_search_service() -> SearchService:
    """Get search service instance."""
    es_service = ElasticsearchService()
    cache_service = CacheService()
    ranking_service = RankingService()
    return SearchService(es_service, cache_service, ranking_service)


@router.get("/search", response_model=APIResponse)
async def search(
    q: str = Query(..., min_length=1, max_length=500, description="Search query"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    sort: SortOrder = Query(SortOrder.RELEVANCE, description="Sort order"),
    domain: Optional[str] = Query(None, description="Filter by domain"),
    date_from: Optional[str] = Query(None, description="Filter from date (ISO 8601)"),
    date_to: Optional[str] = Query(None, description="Filter to date (ISO 8601)"),
    language: Optional[str] = Query(None, description="Filter by language"),
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    fields: Optional[str] = Query(None, description="Comma-separated fields to return"),
    search_service: SearchService = Depends(get_search_service),
    user: dict = Depends(get_current_user)
):
    """
    Search indexed pages.
    
    Returns search results matching the query with optional filters.
    """
    try:
        # Build search request
        from app.models.schemas import SearchFilters
        from datetime import datetime as dt
        
        filters = None
        if domain or date_from or date_to or language or content_type:
            filters = SearchFilters(
                domain=domain,
                date_from=dt.fromisoformat(date_from) if date_from else None,
                date_to=dt.fromisoformat(date_to) if date_to else None,
                language=language,
                content_type=content_type
            )
        
        field_list = fields.split(',') if fields else None
        
        request = SearchRequest(
            q=q,
            limit=limit,
            offset=offset,
            sort=sort,
            filters=filters,
            fields=field_list
        )
        
        # Execute search
        search_data = await search_service.search(request)
        
        return APIResponse(
            success=True,
            data=search_data,
            meta={
                "request_id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except ValueError as e:
        logger.warning(f"Invalid search request: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_QUERY",
                    "message": str(e)
                }
            }
        )
    except Exception as e:
        logger.error(f"Search error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An error occurred while processing your search"
                }
            }
        )


