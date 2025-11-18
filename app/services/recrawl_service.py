"""
Re-crawl service for managing re-crawl requests.
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from app.models.schemas import RecrawlRequest, JobStatus, Priority
from app.services.job_service import JobService
from app.services.queue_service import QueueService
from app.config import settings
import logging
import uuid

logger = logging.getLogger(__name__)


class RecrawlService:
    """Service for handling re-crawl requests."""
    
    def __init__(
        self,
        job_service: JobService,
        queue_service: QueueService
    ):
        self.job_service = job_service
        self.queue_service = queue_service
    
    async def submit_recrawl(self, request: RecrawlRequest) -> Dict[str, Any]:
        """
        Submit a re-crawl request.
        
        Args:
            request: Re-crawl request parameters
            
        Returns:
            Job information including job_id and SLA deadline
        """
        # Generate job ID
        job_id = f"job_{uuid.uuid4().hex[:12]}"
        
        # Calculate SLA deadline based on priority
        sla_hours = self._get_sla_hours(request.priority)
        sla_deadline = datetime.utcnow() + timedelta(hours=sla_hours)
        
        # Estimate completion time (typically 50% of SLA)
        estimated_completion = datetime.utcnow() + timedelta(hours=sla_hours * 0.5)
        
        # Create job record
        job_data = {
            'job_id': job_id,
            'url': str(request.url),
            'status': JobStatus.QUEUED,
            'priority': request.priority,
            'callback_url': str(request.callback_url) if request.callback_url else None,
            'metadata': request.metadata or {},
            'created_at': datetime.utcnow(),
            'sla_deadline': sla_deadline
        }
        
        try:
            # Save job to database
            await self.job_service.create_job(job_data)
            
            # Enqueue job with priority
            queue_priority = self._priority_to_queue_priority(request.priority)
            await self.queue_service.enqueue_recrawl(
                job_id=job_id,
                url=str(request.url),
                priority=queue_priority,
                metadata=request.metadata
            )
            
            logger.info(f"Re-crawl job created: {job_id} for URL: {request.url}")
            
            return {
                'job_id': job_id,
                'url': str(request.url),
                'status': JobStatus.QUEUED.value,
                'priority': request.priority.value,
                'sla_deadline': sla_deadline.isoformat(),
                'estimated_completion': estimated_completion.isoformat(),
                'created_at': job_data['created_at'].isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error submitting re-crawl job: {str(e)}", exc_info=True)
            raise
    
    def _get_sla_hours(self, priority: Priority) -> int:
        """Get SLA hours for priority level."""
        sla_map = {
            Priority.HIGH: settings.RECRAWL_HIGH_PRIORITY_SLA_HOURS,
            Priority.NORMAL: settings.RECRAWL_NORMAL_PRIORITY_SLA_HOURS,
            Priority.LOW: settings.RECRAWL_LOW_PRIORITY_SLA_HOURS
        }
        return sla_map.get(priority, settings.RECRAWL_NORMAL_PRIORITY_SLA_HOURS)
    
    def _priority_to_queue_priority(self, priority: Priority) -> int:
        """Convert priority enum to queue priority integer."""
        # Higher number = higher priority
        priority_map = {
            Priority.HIGH: 10,
            Priority.NORMAL: 5,
            Priority.LOW: 1
        }
        return priority_map.get(priority, 5)


