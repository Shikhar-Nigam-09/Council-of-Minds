import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("council_of_minds.exceptions")

class CouncilOfMindsException(Exception):
    """Base exception for all Council of Minds errors."""
    def __init__(self, message: str, status_code: int = 400, error_category: str = "SYSTEM"):
        self.message = message
        self.status_code = status_code
        self.error_category = error_category
        super().__init__(message)

class ObjectNotFoundException(CouncilOfMindsException):
    """Exception raised when a requested resource is not found."""
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404, error_category="NOT_FOUND")

class AuthenticationException(CouncilOfMindsException):
    """Exception raised when authentication fails or credentials are invalid."""
    def __init__(self, message: str = "Could not validate credentials"):
        super().__init__(message, status_code=401, error_category="AUTH")

class ValidationException(CouncilOfMindsException):
    """Exception raised when request weights or other settings fail validation."""
    def __init__(self, message: str = "Invalid input parameters"):
        super().__init__(message, status_code=400, error_category="VALIDATION")

async def app_exception_handler(request: Request, exc: CouncilOfMindsException) -> JSONResponse:
    """Standardized JSON response wrapper for application exceptions with logging."""
    logger.error(
        f"Application Exception: {exc.__class__.__name__} - {exc.message}",
        extra={
            "event": "application_error",
            "error_category": exc.error_category,
            "status_code": exc.status_code,
            "path": request.url.path
        }
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "status_code": exc.status_code,
            "category": exc.error_category
        }
    )

def setup_exception_handlers(app: FastAPI) -> None:
    """Registers exception handlers onto the FastAPI instance."""
    app.add_exception_handler(CouncilOfMindsException, app_exception_handler)
