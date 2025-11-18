"""
Main FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app.routes import search, recrawl, jobs
from app.middleware import rate_limit, error_handler
from app.config import settings

app = FastAPI(
    title="Search Engine API",
    description="Web-scale search engine API for searching and re-crawling",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS
)

# Custom middleware
app.middleware("http")(rate_limit.rate_limit_middleware)
app.middleware("http")(error_handler.error_handler_middleware)

# Include routers
app.include_router(search.router, prefix="/v1", tags=["search"])
app.include_router(recrawl.router, prefix="/v1", tags=["recrawl"])
app.include_router(jobs.router, prefix="/v1", tags=["jobs"])


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Search Engine API",
        "version": "1.0.0",
        "docs": "/docs"
    }


