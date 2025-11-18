# Search Engine System Architecture

## System Overview

This document describes the architecture of a web-scale search engine capable of handling:
- **4 billion pages crawled per month** (~1,500 pages/second average, ~15,000 pages/second peak)
- **~100 billion search queries per month** (~3,700 queries/second average, ~40,000 queries/second peak)
- **On-demand re-crawl requests** with 1-hour SLA

## Architecture Diagram

```mermaid
graph TB
    subgraph "Load Balancer Layer"
        LB[Load Balancer<br/>NGINX/HAProxy]
    end
    
    subgraph "API Layer"
        API1[Search API Service<br/>FastAPI - Instance 1]
        API2[Search API Service<br/>FastAPI - Instance N]
        API3[Re-crawl API Service<br/>FastAPI - Instance 1]
        API4[Re-crawl API Service<br/>FastAPI - Instance N]
    end
    
    subgraph "Message Queue Layer"
        MQ1[Crawl Queue<br/>RabbitMQ/Kafka]
        MQ2[Re-crawl Queue<br/>RabbitMQ/Kafka<br/>Priority Queue]
        MQ3[Index Queue<br/>Kafka]
    end
    
    subgraph "Crawler Layer"
        C1[Crawler Worker 1]
        C2[Crawler Worker N]
        F1[Fetcher Pool 1]
        F2[Fetcher Pool N]
        URLD[URL Deduplicator<br/>Bloom Filter + Redis]
        RATE[Rate Limiter<br/>Redis]
    end
    
    subgraph "Processing Layer"
        TXT1[Text Extractor<br/>Worker 1]
        TXT2[Text Extractor<br/>Worker N]
        TOK1[Tokenizer<br/>Worker 1]
        TOK2[Tokenizer<br/>Worker N]
        INDEX1[Index Builder<br/>Worker 1]
        INDEX2[Index Builder<br/>Worker N]
    end
    
    subgraph "Storage Layer"
        subgraph "Document Store"
            DOC1[(Document DB<br/>Cassandra/MongoDB<br/>Sharded)]
            DOC2[(Document DB<br/>Replica)]
        end
        
        subgraph "Index Store"
            IDX1[(Inverted Index<br/>Elasticsearch<br/>Sharded)]
            IDX2[(Inverted Index<br/>Replica)]
        end
        
        subgraph "Metadata Store"
            META[(Metadata DB<br/>PostgreSQL<br/>Primary)]
            METAR[(Metadata DB<br/>Read Replica)]
        end
        
        subgraph "Cache Layer"
            CACHE1[(Redis Cluster<br/>Query Cache)]
            CACHE2[(Redis Cluster<br/>Session/State)]
        end
        
        subgraph "Object Store"
            OBJ[(Object Storage<br/>S3/GCS<br/>Raw HTML)]
        end
    end
    
    subgraph "Search Layer"
        SEARCH1[Search Service<br/>Instance 1]
        SEARCH2[Search Service<br/>Instance N]
        RANK[Ranking Service<br/>ML Model Server]
    end
    
    subgraph "Monitoring & Coordination"
        MON[Monitoring<br/>Prometheus/Grafana]
        COORD[Coordination<br/>Zookeeper/etcd]
    end
    
    LB --> API1
    LB --> API2
    LB --> API3
    LB --> API4
    
    API1 --> CACHE1
    API2 --> CACHE1
    API3 --> MQ2
    API4 --> MQ2
    
    API1 --> SEARCH1
    API2 --> SEARCH2
    SEARCH1 --> IDX1
    SEARCH2 --> IDX2
    SEARCH1 --> RANK
    SEARCH2 --> RANK
    SEARCH1 --> DOC1
    SEARCH2 --> DOC2
    
    MQ1 --> C1
    MQ1 --> C2
    MQ2 --> C1
    MQ2 --> C2
    
    C1 --> F1
    C2 --> F2
    C1 --> URLD
    C2 --> URLD
    C1 --> RATE
    C2 --> RATE
    
    F1 --> OBJ
    F2 --> OBJ
    F1 --> MQ3
    F2 --> MQ3
    
    MQ3 --> TXT1
    MQ3 --> TXT2
    TXT1 --> TOK1
    TXT2 --> TOK2
    TOK1 --> INDEX1
    TOK2 --> INDEX2
    
    INDEX1 --> IDX1
    INDEX2 --> IDX2
    INDEX1 --> DOC1
    INDEX2 --> DOC2
    INDEX1 --> META
    INDEX2 --> META
    
    API1 --> META
    API2 --> METAR
    API3 --> META
    API4 --> METAR
    
    C1 --> MON
    C2 --> MON
    API1 --> MON
    API2 --> MON
```

## Core Services

### 1. Load Balancer Layer
**Purpose**: Distribute incoming traffic across multiple API instances
- **Technology**: NGINX or HAProxy
- **Scaling**: Horizontal scaling with health checks
- **Features**: SSL termination, request routing, rate limiting at edge

### 2. API Services

#### Search API Service
**Purpose**: Handle search queries from clients
- **Technology**: FastAPI (async Python)
- **Scaling Strategy**:
  - Stateless design allows horizontal scaling
  - Auto-scaling based on CPU/memory/request queue depth
  - Target: 100-200 requests/second per instance
  - Estimated: 200-400 instances for peak load (40K qps)
- **Features**:
  - Query caching (Redis)
  - Request validation
  - Rate limiting per client
  - Response compression

#### Re-crawl API Service
**Purpose**: Accept and queue re-crawl requests
- **Technology**: FastAPI (async Python)
- **Scaling Strategy**:
  - Separate from search API to isolate workloads
  - Fewer instances needed (lower traffic)
  - Estimated: 10-20 instances
- **Features**:
  - Priority queue management
  - SLA tracking
  - Job status updates

### 3. Message Queue Layer

#### Crawl Queue
**Purpose**: Queue URLs for initial crawling
- **Technology**: RabbitMQ or Apache Kafka
- **Scaling Strategy**:
  - Partitioned queues for parallel processing
  - Multiple consumers per partition
  - Dead letter queues for failed crawls
- **Throughput**: ~15,000 messages/second peak

#### Re-crawl Queue
**Purpose**: Priority queue for on-demand re-crawls
- **Technology**: RabbitMQ with priority queues or Kafka with priority partitions
- **Scaling Strategy**:
  - Separate from regular crawl queue
  - Higher priority processing
  - SLA monitoring and alerting

#### Index Queue
**Purpose**: Queue processed documents for indexing
- **Technology**: Kafka (for high throughput)
- **Scaling Strategy**:
  - Multiple partitions for parallel processing
  - Consumer groups for load distribution
  - Exactly-once semantics

### 4. Crawler Layer

#### Crawler Workers
**Purpose**: Orchestrate crawling process
- **Technology**: Python with asyncio
- **Scaling Strategy**:
  - Horizontal scaling: 100-200 worker instances
  - Each worker manages a pool of fetchers
  - Dynamic scaling based on queue depth
- **Features**:
  - URL normalization
  - Robots.txt compliance
  - Crawl delay management

#### Fetcher Pools
**Purpose**: Execute HTTP requests to fetch pages
- **Technology**: Python aiohttp or httpx
- **Scaling Strategy**:
  - Each crawler worker manages 50-100 concurrent fetchers
  - Connection pooling and keep-alive
  - Total: 5,000-20,000 concurrent connections
- **Features**:
  - Retry logic with exponential backoff
  - Timeout handling
  - User-agent rotation
  - Cookie management

#### URL Deduplicator
**Purpose**: Prevent duplicate crawls
- **Technology**: Bloom Filter (in-memory) + Redis (persistent)
- **Scaling Strategy**:
  - Distributed Bloom Filter across Redis cluster
  - Sharding by URL hash
  - Periodic cleanup of old entries
- **Capacity**: Billions of URLs with minimal memory

#### Rate Limiter
**Purpose**: Respect domain rate limits
- **Technology**: Redis with sliding window algorithm
- **Scaling Strategy**:
  - Per-domain rate limiting
  - Distributed counters in Redis
  - Configurable limits per domain

### 5. Processing Layer

#### Text Extractor Workers
**Purpose**: Extract text content from HTML
- **Technology**: Python with BeautifulSoup/lxml
- **Scaling Strategy**:
  - Horizontal scaling: 50-100 workers
  - CPU-intensive, scale based on CPU utilization
  - Process in parallel with multiple threads per worker
- **Features**:
  - HTML parsing
  - JavaScript rendering (headless browser for SPA)
  - Content cleaning and normalization

#### Tokenizer Workers
**Purpose**: Tokenize and normalize text
- **Technology**: Python with NLTK/spaCy
- **Scaling Strategy**:
  - Horizontal scaling: 50-100 workers
  - CPU-intensive processing
  - Batch processing for efficiency
- **Features**:
  - Language detection
  - Tokenization
  - Stop word removal
  - Stemming/lemmatization
  - N-gram generation

#### Index Builder Workers
**Purpose**: Build inverted index entries
- **Technology**: Python
- **Scaling Strategy**:
  - Horizontal scaling: 50-100 workers
  - Batch writes to index store
  - Local buffering before bulk writes
- **Features**:
  - Term frequency calculation
  - Document frequency tracking
  - Positional information storage

### 6. Storage Layer

#### Document Store (Cassandra/MongoDB)
**Purpose**: Store full document content and metadata
- **Technology**: Apache Cassandra or MongoDB (sharded)
- **Scaling Strategy**:
  - Horizontal sharding by document ID hash
  - Replication factor: 3 for availability
  - Read replicas for search queries
  - Estimated: 50-100 nodes
- **Schema**:
  - Document ID (primary key)
  - URL, title, content, metadata
  - Timestamps (crawl, index, update)
  - Status fields

#### Inverted Index (Elasticsearch)
**Purpose**: Store searchable inverted index
- **Technology**: Elasticsearch cluster
- **Scaling Strategy**:
  - Sharded by term hash
  - Replication factor: 2-3
  - Separate clusters for read/write if needed
  - Estimated: 100-200 nodes
- **Index Structure**:
  - Term → [Document IDs with TF-IDF scores, positions]
  - Distributed across shards
  - Optimized for fast lookups

#### Metadata Database (PostgreSQL)
**Purpose**: Store crawl jobs, status, and system metadata
- **Technology**: PostgreSQL with read replicas
- **Scaling Strategy**:
  - Primary for writes, multiple read replicas
  - Connection pooling (PgBouncer)
  - Partitioning by date/job_id
  - Estimated: 1 primary + 5-10 read replicas
- **Schema**:
  - Crawl jobs table
  - URL status table
  - System configuration
  - Analytics and metrics

#### Cache Layer (Redis Cluster)
**Purpose**: Cache frequent queries and session data
- **Technology**: Redis Cluster
- **Scaling Strategy**:
  - Distributed across multiple nodes
  - Sharding by key hash
  - TTL-based eviction
  - Estimated: 20-50 nodes
- **Use Cases**:
  - Query result caching (TTL: 5-15 minutes)
  - Session storage
  - Rate limiting counters
  - URL deduplication

#### Object Storage (S3/GCS)
**Purpose**: Store raw HTML content
- **Technology**: AWS S3 or Google Cloud Storage
- **Scaling Strategy**:
  - Virtually unlimited capacity
  - Lifecycle policies for old content
  - CDN integration for fast retrieval
- **Organization**:
  - Partitioned by date/crawl_id
  - Compression (gzip) for storage efficiency

### 7. Search Layer

#### Search Service
**Purpose**: Execute search queries against index
- **Technology**: Python (FastAPI) with Elasticsearch client
- **Scaling Strategy**:
  - Stateless, horizontally scalable
  - Connection pooling to Elasticsearch
  - Query result caching
  - Estimated: 100-200 instances
- **Features**:
  - Query parsing and expansion
  - Multi-field search
  - Faceted search
  - Result pagination

#### Ranking Service
**Purpose**: Apply ML-based ranking to search results
- **Technology**: TensorFlow Serving or PyTorch Serve
- **Scaling Strategy**:
  - Model serving with GPU acceleration
  - Batch inference for efficiency
  - A/B testing framework
  - Estimated: 10-20 GPU instances
- **Features**:
  - Relevance scoring
  - Personalization (if applicable)
  - Click-through rate prediction

### 8. Monitoring & Coordination

#### Monitoring (Prometheus/Grafana)
**Purpose**: System observability
- **Metrics**: Request rates, latencies, error rates, queue depths, resource utilization
- **Alerts**: SLA violations, high error rates, queue backlogs
- **Dashboards**: Real-time system health, query performance, crawl progress

#### Coordination (Zookeeper/etcd)
**Purpose**: Service discovery and configuration management
- **Use Cases**: Leader election, distributed locks, configuration distribution

## Scaling Strategies

### Horizontal Scaling
- All stateless services scale horizontally
- Database sharding for write scalability
- Read replicas for read scalability
- Auto-scaling based on metrics (CPU, memory, queue depth, latency)

### Caching Strategy
- Multi-layer caching:
  - CDN for static assets
  - Redis for query results
  - Application-level caching
- Cache invalidation on document updates

### Load Distribution
- Consistent hashing for sharding
- Round-robin with health checks for stateless services
- Priority queues for SLA-bound requests

### Fault Tolerance
- Replication for all critical data stores
- Circuit breakers for external service calls
- Graceful degradation (serve cached results if index unavailable)
- Automatic failover for primary databases

### Performance Optimizations
- Async I/O throughout (FastAPI, aiohttp)
- Connection pooling
- Batch processing where possible
- Compression for network transfer
- Efficient serialization (Protocol Buffers, MessagePack)

## Capacity Planning

### Crawl Capacity
- 4 billion pages/month = ~1,500 pages/second average
- Peak: ~15,000 pages/second (10x average)
- With 100 crawler workers × 50 fetchers = 5,000 concurrent connections
- Average response time: 2 seconds → 2,500 pages/second capacity
- Need: 6-8 crawler workers for average, 60-80 for peak

### Query Capacity
- 100 billion queries/month = ~3,700 queries/second average
- Peak: ~40,000 queries/second (10x average)
- Each API instance: 100-200 qps → Need 200-400 instances for peak
- With caching (50% hit rate): Actual backend load ~20,000 qps

### Storage Estimates
- Average page size: 50KB HTML + 10KB metadata = 60KB
- 4 billion pages/month × 60KB = 240TB/month
- With compression (3:1): ~80TB/month
- Index size: ~10-20% of content = 8-16TB/month
- Total: ~100TB/month growth

## SLA Management

### Re-crawl SLA (1 hour)
- Priority queue with dedicated workers
- SLA tracking and alerting
- Automatic escalation for violations
- Capacity reservation for priority jobs


