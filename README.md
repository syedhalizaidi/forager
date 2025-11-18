# Scalable Search Engine System

A web-scale search engine API capable of handling billions of pages and queries.

## Project Structure

```
fordge/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py              # Application configuration
│   ├── models/
│   │   └── schemas.py         # Pydantic models for request/response
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── search.py          # Search endpoint
│   │   ├── recrawl.py         # Re-crawl endpoint
│   │   └── jobs.py            # Job status endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── search_service.py  # Search business logic
│   │   ├── recrawl_service.py # Re-crawl business logic
│   │   ├── job_service.py     # Job management logic
│   │   ├── mock_services.py   # Mock implementations (ORM, cache, etc.)
│   │   └── tasks.py           # Background task handlers
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── rate_limit.py      # Rate limiting middleware
│   │   └── error_handler.py   # Error handling middleware
│   └── dependencies.py        # FastAPI dependencies (auth, etc.)
├── ARCHITECTURE.md            # System architecture documentation
├── API_SPECIFICATION.md       # RESTful API specification
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## Features

- **Search API**: Query indexed pages with filtering and pagination
- **Re-crawl API**: Submit URLs for re-crawling with SLA guarantees
- **Job Status API**: Track crawl/re-crawl job status
- **Rate Limiting**: Per-user rate limiting with Redis
- **Caching**: Query result caching for performance
- **Scalable Architecture**: Designed for horizontal scaling

## Architecture Highlights

### Scalability Features

1. **Stateless API Services**: All API services are stateless, enabling horizontal scaling
2. **Message Queues**: Asynchronous job processing with priority queues
3. **Caching Layer**: Multi-layer caching (Redis, application-level)
4. **Database Sharding**: Horizontal sharding for write scalability
5. **Read Replicas**: Separate read replicas for query performance
6. **Load Balancing**: NGINX/HAProxy for traffic distribution

### Key Components

- **Crawler Layer**: Distributed crawlers with rate limiting and deduplication
- **Processing Layer**: Parallel text extraction, tokenization, and indexing
- **Storage Layer**: 
  - Elasticsearch for inverted index
  - Cassandra/MongoDB for document store
  - PostgreSQL for metadata
  - Redis for caching
  - S3/GCS for raw HTML storage
- **Search Layer**: ML-powered ranking and relevance scoring

## API Endpoints

### Search
```
GET /v1/search?q=query&limit=20
```

### Re-crawl
```
POST /v1/recrawl
{
  "url": "https://example.com/page",
  "priority": "high"
}
```

### Job Status
```
GET /v1/jobs/{job_id}
GET /v1/jobs?status=completed&limit=50
```

See `API_SPECIFICATION.md` for complete API documentation.

## Design Principles

### Separation of Concerns

1. **Routes**: Handle HTTP requests/responses, validation
2. **Services**: Business logic and orchestration
3. **Models**: Data structures and validation
4. **Tasks**: Background processing
5. **Middleware**: Cross-cutting concerns (auth, rate limiting, error handling)

### Scalability Patterns

1. **Async I/O**: FastAPI with async/await throughout
2. **Connection Pooling**: Efficient database/Redis connections
3. **Batch Processing**: Bulk operations where possible
4. **Caching**: Aggressive caching with appropriate TTLs
5. **Queue-based Processing**: Decouple API from background work

### Code Quality

- Type hints throughout
- Pydantic for validation
- Dependency injection for testability
- Comprehensive error handling
- Structured logging
- RESTful best practices

## Running the Application

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Notes

- This is a design/architecture demonstration
- Mock services are used for ORM, cache, and external services
- In production, replace mocks with actual implementations:
  - Database: SQLAlchemy, asyncpg, or similar
  - Cache: Redis client (aioredis)
  - Elasticsearch: Official Python client
  - Queue: Celery with RabbitMQ/Kafka
  - Authentication: JWT or OAuth2

## Capacity Estimates

- **Crawl Capacity**: 4 billion pages/month (~15K pages/second peak)
- **Query Capacity**: 100 billion queries/month (~40K queries/second peak)
- **Storage Growth**: ~100TB/month (with compression)

See `ARCHITECTURE.md` for detailed capacity planning and scaling strategies.


