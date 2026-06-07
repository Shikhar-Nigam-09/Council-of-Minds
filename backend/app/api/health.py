import os
import logging
from fastapi import APIRouter
from app.core.config import settings

logger = logging.getLogger("council_of_minds")
router = APIRouter()

@router.get("", status_code=200)
async def health_check():
    """System health status endpoint checking config state and storage paths."""
    # Check GROQ setup (API Key configuration)
    groq_configured = bool(
        settings.GROQ_API_KEY 
        and settings.GROQ_API_KEY.strip() != "" 
        and not settings.GROQ_API_KEY.startswith("gsk_xxxx")
    )
    
    # Check Vector Store Path availability
    vector_path_ready = False
    try:
        os.makedirs(settings.VECTOR_STORE_PATH, exist_ok=True)
        vector_path_ready = os.path.exists(settings.VECTOR_STORE_PATH)
    except Exception as e:
        logger.error(f"Failed to verify or create vector store directory: {e}")

    return {
        "status": "ok",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
        "groq_connected": groq_configured,
        "vector_stores_ready": vector_path_ready
    }

@router.get("/cache", status_code=200)
async def cache_metrics():
    """Returns exact-match multi-tier cache performance metrics."""
    from app.core.cache import cache
    return cache.get_metrics()
