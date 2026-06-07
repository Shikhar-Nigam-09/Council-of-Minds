"""
core/resilience.py
------------------
Zero-dependency retry and timeout decorators for asynchronous operations.
Used to harden LLM calls, external API requests, and database persistence.
"""
import asyncio
import logging
from typing import Callable, Any, TypeVar, Optional, Tuple, Type
from functools import wraps

logger = logging.getLogger("council_of_minds.core.resilience")

T = TypeVar("T")

def with_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 10.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
):
    """
    Decorator to retry an async function with exponential backoff.
    
    Parameters
    ----------
    max_retries : int
        Maximum number of times to retry the function.
    base_delay : float
        Initial delay between retries in seconds.
    max_delay : float
        Maximum delay between retries in seconds.
    exceptions : Tuple[Type[Exception], ...]
        Tuple of exception types to catch and retry on.
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            delay = base_delay
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_retries - 1:
                        logger.error(f"Resilience: All {max_retries} retries exhausted for {func.__name__}. Final error: {e}")
                        raise
                    
                    logger.warning(
                        f"Resilience: Retry {attempt + 1}/{max_retries} for {func.__name__} "
                        f"after error: {type(e).__name__}({e}). Waiting {delay:.1f}s..."
                    )
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, max_delay)
        return wrapper
    return decorator


def with_timeout(seconds: float):
    """
    Decorator to apply a maximum execution time limit to an async function.
    
    Parameters
    ----------
    seconds : float
        Maximum allowed duration in seconds before throwing asyncio.TimeoutError.
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError:
                logger.error(f"Resilience: {func.__name__} timed out after {seconds} seconds.")
                raise
        return wrapper
    return decorator
