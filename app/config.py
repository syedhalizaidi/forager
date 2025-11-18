"""
Application configuration.
"""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings."""
    
    # API Settings
    API_V1_PREFIX: str = "/v1"
    ALLOWED_ORIGINS: List[str] = ["*"]
    ALLOWED_HOSTS: List[str] = ["*"]
    
    # Database
    DATABASE_URL: str = "postgresql://user:pass@localhost/db"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Elasticsearch
    ELASTICSEARCH_URL: str = "http://localhost:9200"
    ELASTICSEARCH_INDEX: str = "search_index"
    
    # Message Queue
    RABBITMQ_URL: str = "amqp://guest:guest@localhost:5672/"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    
    # Cache
    CACHE_TTL: int = 300  # 5 minutes
    QUERY_CACHE_TTL: int = 900  # 15 minutes
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    DEFAULT_RATE_LIMIT: int = 1000  # requests per minute
    
    # Re-crawl SLA
    RECRAWL_HIGH_PRIORITY_SLA_HOURS: int = 1
    RECRAWL_NORMAL_PRIORITY_SLA_HOURS: int = 4
    RECRAWL_LOW_PRIORITY_SLA_HOURS: int = 24
    
    # Security
    API_KEY_HEADER: str = "Authorization"
    WEBHOOK_SECRET: str = "your-webhook-secret"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()


