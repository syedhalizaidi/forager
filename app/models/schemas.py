"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel, Field, HttpUrl, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class JobStatus(str, Enum):
    """Job status enumeration."""
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Priority(str, Enum):
    """Priority level enumeration."""
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class SortOrder(str, Enum):
    """Search sort order enumeration."""
    RELEVANCE = "relevance"
    DATE_DESC = "date_desc"
    DATE_ASC = "date_asc"


# Search Schemas
class SearchFilters(BaseModel):
    """Search filter parameters."""
    domain: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    language: Optional[str] = None
    content_type: Optional[str] = None


class SearchRequest(BaseModel):
    """Search request parameters."""
    q: str = Field(..., min_length=1, max_length=500, description="Search query")
    limit: int = Field(20, ge=1, le=100, description="Number of results")
    offset: int = Field(0, ge=0, description="Offset for pagination")
    sort: SortOrder = Field(SortOrder.RELEVANCE, description="Sort order")
    filters: Optional[SearchFilters] = None
    fields: Optional[List[str]] = None


class SearchResult(BaseModel):
    """Individual search result."""
    id: str
    url: str
    title: str
    snippet: str
    relevance_score: float = Field(..., ge=0.0, le=1.0)
    crawled_at: datetime
    indexed_at: datetime
    metadata: Dict[str, Any]


class SearchResponse(BaseModel):
    """Search response."""
    results: List[SearchResult]
    total: int
    query_time_ms: float


# Re-crawl Schemas
class RecrawlRequest(BaseModel):
    """Re-crawl request."""
    url: HttpUrl = Field(..., description="URL to re-crawl")
    priority: Priority = Field(Priority.HIGH, description="Priority level")
    callback_url: Optional[HttpUrl] = Field(None, description="Webhook callback URL")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Custom metadata")
    
    @validator('url')
    def validate_url_scheme(cls, v):
        """Ensure URL is HTTP or HTTPS."""
        if v.scheme not in ['http', 'https']:
            raise ValueError('URL must be HTTP or HTTPS')
        return v


class RecrawlResponse(BaseModel):
    """Re-crawl response."""
    job_id: str
    url: str
    status: JobStatus
    priority: Priority
    sla_deadline: datetime
    estimated_completion: datetime
    created_at: datetime


# Job Status Schemas
class JobResult(BaseModel):
    """Job result details."""
    http_status: Optional[int] = None
    content_length: Optional[int] = None
    indexed: bool = False
    indexed_at: Optional[datetime] = None


class JobError(BaseModel):
    """Job error details."""
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None


class JobStatusResponse(BaseModel):
    """Job status response."""
    job_id: str
    url: str
    status: JobStatus
    priority: Priority
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    sla_deadline: datetime
    sla_status: Optional[str] = None  # "met", "violated", "pending"
    result: Optional[JobResult] = None
    error: Optional[JobError] = None


class JobListItem(BaseModel):
    """Job list item (simplified)."""
    job_id: str
    url: str
    status: JobStatus
    priority: Priority
    created_at: datetime
    completed_at: Optional[datetime] = None


class JobListResponse(BaseModel):
    """Job list response."""
    jobs: List[JobListItem]
    pagination: Dict[str, Any]


# Common Response Schemas
class APIResponse(BaseModel):
    """Standard API response wrapper."""
    success: bool
    data: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    meta: Dict[str, Any]


class ErrorDetail(BaseModel):
    """Error detail structure."""
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None


