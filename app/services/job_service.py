"""
Job service for managing crawl/re-crawl job status.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
from app.models.schemas import JobStatus, JobStatusResponse, JobListItem
from app.services.database_service import DatabaseService
import logging

logger = logging.getLogger(__name__)


class JobService:
    """Service for managing job status and metadata."""
    
    def __init__(self, db_service: DatabaseService):
        self.db_service = db_service
    
    async def create_job(self, job_data: Dict[str, Any]) -> None:
        """Create a new job record."""
        await self.db_service.create_job(job_data)
    
    async def get_job(self, job_id: str) -> Optional[JobStatusResponse]:
        """
        Get job status by ID.
        
        Args:
            job_id: Job identifier
            
        Returns:
            Job status response or None if not found
        """
        job = await self.db_service.get_job(job_id)
        if not job:
            return None
        
        # Calculate SLA status
        sla_status = self._calculate_sla_status(job)
        
        return JobStatusResponse(
            job_id=job['job_id'],
            url=job['url'],
            status=JobStatus(job['status']),
            priority=job['priority'],
            created_at=job['created_at'],
            started_at=job.get('started_at'),
            completed_at=job.get('completed_at'),
            sla_deadline=job['sla_deadline'],
            sla_status=sla_status,
            result=job.get('result'),
            error=job.get('error')
        )
    
    async def list_jobs(
        self,
        status: Optional[JobStatus] = None,
        priority: Optional[str] = None,
        url: Optional[str] = None,
        created_from: Optional[datetime] = None,
        created_to: Optional[datetime] = None,
        cursor: Optional[str] = None,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        List jobs with filtering and pagination.
        
        Returns:
            Dictionary with jobs list and pagination info
        """
        filters = {}
        if status:
            filters['status'] = status.value
        if priority:
            filters['priority'] = priority
        if url:
            filters['url'] = url
        if created_from:
            filters['created_from'] = created_from
        if created_to:
            filters['created_to'] = created_to
        
        result = await self.db_service.list_jobs(
            filters=filters,
            cursor=cursor,
            limit=limit
        )
        
        jobs = [
            JobListItem(
                job_id=job['job_id'],
                url=job['url'],
                status=JobStatus(job['status']),
                priority=job['priority'],
                created_at=job['created_at'],
                completed_at=job.get('completed_at')
            )
            for job in result['jobs']
        ]
        
        return {
            'jobs': [job.dict() for job in jobs],
            'pagination': result['pagination']
        }
    
    async def update_job_status(
        self,
        job_id: str,
        status: JobStatus,
        **kwargs
    ) -> None:
        """Update job status and related fields."""
        update_data = {'status': status.value, **kwargs}
        await self.db_service.update_job(job_id, update_data)
    
    def _calculate_sla_status(self, job: Dict[str, Any]) -> Optional[str]:
        """Calculate SLA status for a job."""
        if job['status'] == JobStatus.COMPLETED.value:
            completed_at = job.get('completed_at')
            if completed_at and completed_at <= job['sla_deadline']:
                return "met"
            elif completed_at:
                return "violated"
        elif job['status'] in [JobStatus.QUEUED.value, JobStatus.IN_PROGRESS.value, JobStatus.PROCESSING.value]:
            if datetime.utcnow() > job['sla_deadline']:
                return "violated"
            return "pending"
        return None


