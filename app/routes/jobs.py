"""
Job status API routes.
"""
from fastapi import APIRouter, HTTPException, status, Query, Depends
from typing import Optional
from datetime import datetime
from app.models.schemas import (
    JobStatusResponse,
    JobListResponse,
    APIResponse,
    JobStatus as JobStatusEnum
)
from app.services.job_service import JobService
from app.services.database_service import DatabaseService
from app.dependencies import get_current_user
import uuid
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


# Dependency injection for services
def get_job_service() -> JobService:
    """Get job service instance."""
    db_service = DatabaseService()
    return JobService(db_service)


@router.get("/jobs/{job_id}", response_model=APIResponse)
async def get_job_status(
    job_id: str,
    job_service: JobService = Depends(get_job_service),
    user: dict = Depends(get_current_user)
):
    """
    Get crawl/re-crawl job status.
    
    Returns detailed status information for a specific job.
    """
    try:
        job = await job_service.get_job(job_id)
        
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": {
                        "code": "JOB_NOT_FOUND",
                        "message": f"Job {job_id} not found"
                    }
                }
            )
        
        return APIResponse(
            success=True,
            data=job.dict(),
            meta={
                "request_id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An error occurred while retrieving job status"
                }
            }
        )


@router.get("/jobs", response_model=APIResponse)
async def list_jobs(
    status: Optional[JobStatusEnum] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    url: Optional[str] = Query(None, description="Filter by URL (partial match)"),
    created_from: Optional[str] = Query(None, description="Filter jobs created after (ISO 8601)"),
    created_to: Optional[str] = Query(None, description="Filter jobs created before (ISO 8601)"),
    cursor: Optional[str] = Query(None, description="Pagination cursor"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    job_service: JobService = Depends(get_job_service),
    user: dict = Depends(get_current_user)
):
    """
    List crawl/re-crawl jobs with filtering and pagination.
    """
    try:
        # Parse datetime strings
        created_from_dt = None
        created_to_dt = None
        
        if created_from:
            try:
                created_from_dt = datetime.fromisoformat(created_from.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid date format for created_from"
                )
        
        if created_to:
            try:
                created_to_dt = datetime.fromisoformat(created_to.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid date format for created_to"
                )
        
        # Get jobs
        result = await job_service.list_jobs(
            status=status,
            priority=priority,
            url=url,
            created_from=created_from_dt,
            created_to=created_to_dt,
            cursor=cursor,
            limit=limit
        )
        
        return APIResponse(
            success=True,
            data=result,
            meta={
                "request_id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing jobs: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An error occurred while listing jobs"
                }
            }
        )


