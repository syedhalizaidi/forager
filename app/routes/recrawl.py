"""
Re-crawl API routes.
"""
from fastapi import APIRouter, HTTPException, status, Depends
from app.models.schemas import (
    RecrawlRequest,
    RecrawlResponse,
    APIResponse
)
from app.services.recrawl_service import RecrawlService
from app.services.job_service import JobService
from app.services.queue_service import QueueService
from app.services.database_service import DatabaseService
from app.dependencies import get_current_user
import uuid
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


# Dependency injection for services
def get_recrawl_service() -> RecrawlService:
    """Get re-crawl service instance."""
    db_service = DatabaseService()
    job_service = JobService(db_service)
    queue_service = QueueService()
    return RecrawlService(job_service, queue_service)


@router.post("/recrawl", response_model=APIResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_recrawl(
    request: RecrawlRequest,
    recrawl_service: RecrawlService = Depends(get_recrawl_service),
    user: dict = Depends(get_current_user)
):
    """
    Submit a URL for re-crawling.
    
    Returns job information with SLA deadline.
    """
    try:
        # Submit re-crawl request
        job_data = await recrawl_service.submit_recrawl(request)
        
        return APIResponse(
            success=True,
            data=job_data,
            meta={
                "request_id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except ValueError as e:
        logger.warning(f"Invalid re-crawl request: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_URL",
                    "message": str(e)
                }
            }
        )
    except Exception as e:
        logger.error(f"Error submitting re-crawl: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An error occurred while submitting the re-crawl request"
                }
            }
        )


