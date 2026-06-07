import logging
import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import time
import uuid

from app.core.config import settings
from app.core.exceptions import setup_exception_handlers
from app.core.logging import setup_logging, correlation_id_var

# Configure structured JSON logging
setup_logging(level=logging.INFO if settings.ENVIRONMENT != "production" else logging.WARNING)
logger = logging.getLogger("council_of_minds")

logger.info("Starting FastAPI Application Initialization...")

# Initialize FastAPI App
app = FastAPI(
    title="Council of Minds AI API",
    version="1.0.0",
    description="Multi-agent AI reasoning and document analysis backend."
)

@app.middleware("http")
async def monitoring_middleware(request: Request, call_next):
    """Generates Correlation ID and tracks API response time."""
    req_id = str(uuid.uuid4())
    correlation_id_var.set(req_id)
    
    start_time = time.perf_counter()
    
    try:
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = req_id
        duration_ms = int((time.perf_counter() - start_time) * 1000)
        
        logger.info(
            f"HTTP Request {request.method} {request.url.path} completed in {duration_ms}ms",
            extra={
                "event": "api_request",
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms
            }
        )
        return response
    except Exception as e:
        duration_ms = int((time.perf_counter() - start_time) * 1000)
        logger.error(
            f"HTTP Request {request.method} {request.url.path} failed in {duration_ms}ms",
            extra={
                "event": "api_request",
                "method": request.method,
                "path": request.url.path,
                "status_code": 500,
                "duration_ms": duration_ms
            },
            exc_info=True
        )
        raise



from app.core.security_middleware import RateLimitMiddleware, SecurityHeadersMiddleware

logger.info("Configuring security middlewares...")
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware, max_requests=120, window_seconds=60)

logger.info("Configuring CORS middleware...")
# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("Configuring global exception handlers...")
# Setup custom exception handlers
setup_exception_handlers(app)

# Import routers
from app.api import health, auth, preferences, documents, questions

logger.info("Registering API Routers onto main application app...")
# Mount routers
app.include_router(health.router, prefix="/api/v1/health", tags=["Health"])
logger.info("Registered health router at /api/v1/health")

app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
logger.info("Registered auth router at /api/v1/auth")

app.include_router(preferences.router, prefix="/api/v1/preferences", tags=["Preferences"])
logger.info("Registered preferences router at /api/v1/preferences")

app.include_router(documents.router, prefix="/api/v1/documents", tags=["Documents"])
logger.info("Registered documents router at /api/v1/documents")

app.include_router(questions.router, prefix="/api/v1/questions", tags=["Questions"])
logger.info("Registered questions router at /api/v1/questions")

logger.info("FastAPI Application Initialization Complete.")
