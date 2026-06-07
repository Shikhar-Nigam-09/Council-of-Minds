import time
import logging
from typing import Dict, Tuple
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger("council_of_minds.security")

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    In-memory rate limiter using a sliding window.
    Default: 100 requests per minute per IP.
    """
    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._cache: Dict[str, Tuple[int, float]] = {}

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "127.0.0.1"
        current_time = time.time()
        
        # Cleanup expired cache occasionally to prevent memory leaks
        # For a production system without Redis, this is a basic approach.
        if len(self._cache) > 10000:
            self._cache = {k: v for k, v in self._cache.items() if current_time - v[1] < self.window_seconds}
            
        requests_count, first_request_time = self._cache.get(client_ip, (0, current_time))
        
        if current_time - first_request_time > self.window_seconds:
            # Reset window
            self._cache[client_ip] = (1, current_time)
        else:
            if requests_count >= self.max_requests:
                logger.warning(f"RateLimit: Throttling IP {client_ip}. Exceeded {self.max_requests} reqs in {self.window_seconds}s.")
                return JSONResponse(
                    status_code=429,
                    content={"error": "TooManyRequests", "message": "Rate limit exceeded. Try again later."}
                )
            self._cache[client_ip] = (requests_count + 1, first_request_time)
            
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Injects essential security headers into every response."""
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Prevent browsers from MIME-sniffing a response away from the declared content-type
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # Prevent clickjacking by forbidding rendering inside an iframe
        response.headers["X-Frame-Options"] = "DENY"
        
        # Enable browser XSS filtering
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # Enforce HTTPS (HSTS)
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # Basic Content Security Policy
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none';"
        
        return response
