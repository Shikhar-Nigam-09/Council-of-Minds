import json
import logging
import time
from functools import wraps
from typing import Any, Callable
from contextvars import ContextVar
import uuid

# Global ContextVar for request tracing
correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="system")

class JSONFormatter(logging.Formatter):
    """Formats log records as structured JSON."""
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "correlation_id": correlation_id_var.get(),
            "message": record.getMessage(),
        }
        
        # Inject standard extra fields if they exist
        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = record.duration_ms
        if hasattr(record, "event"):
            log_data["event"] = record.event
        if hasattr(record, "error_category"):
            log_data["error_category"] = record.error_category
            
        # Exception details
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_data)

def setup_logging(level: int = logging.INFO) -> None:
    """Configures the root logger to output structured JSON."""
    root_logger = logging.getLogger()
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    root_logger.addHandler(handler)
    root_logger.setLevel(level)
    
    # Configure our specific app logger
    app_logger = logging.getLogger("council_of_minds")
    app_logger.setLevel(level)

def track_performance(task_name: str):
    """
    Decorator to track the execution time of a synchronous or asynchronous function.
    Emits a structured 'timing' event to the JSON log.
    """
    def decorator(func: Callable) -> Callable:
        import asyncio
        if asyncio.iscoroutinefunction(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs) -> Any:
                logger = logging.getLogger("council_of_minds.performance")
                start_time = time.perf_counter()
                try:
                    result = await func(*args, **kwargs)
                    return result
                finally:
                    duration_ms = int((time.perf_counter() - start_time) * 1000)
                    logger.info(
                        f"Task '{task_name}' completed in {duration_ms}ms",
                        extra={"event": "timing", "task_name": task_name, "duration_ms": duration_ms}
                    )
            return async_wrapper
        else:
            @wraps(func)
            def sync_wrapper(*args, **kwargs) -> Any:
                logger = logging.getLogger("council_of_minds.performance")
                start_time = time.perf_counter()
                try:
                    result = func(*args, **kwargs)
                    return result
                finally:
                    duration_ms = int((time.perf_counter() - start_time) * 1000)
                    logger.info(
                        f"Task '{task_name}' completed in {duration_ms}ms",
                        extra={"event": "timing", "task_name": task_name, "duration_ms": duration_ms}
                    )
            return sync_wrapper
    return decorator
