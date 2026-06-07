import time
import threading
import logging
from typing import Any, Optional, Dict
from app.core.config import settings

logger = logging.getLogger("council_of_minds.cache")

class CacheManager:
    """
    Thread-safe, exact-match, in-memory cache manager.
    Supports metrics tracking and configurable TTL.
    """
    def __init__(self):
        self.enabled: bool = settings.CACHE_ENABLED
        self.ttl: int = settings.CACHE_TTL_SECONDS
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        
        # Metrics
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[Any]:
        if not self.enabled:
            return None
            
        with self._lock:
            entry = self._cache.get(key)
            if entry:
                if time.time() - entry['timestamp'] < self.ttl:
                    self.hits += 1
                    logger.debug(f"Cache HIT for key: {key}")
                    return entry['value']
                else:
                    # Expired
                    del self._cache[key]
                    
            self.misses += 1
            logger.debug(f"Cache MISS for key: {key}")
            return None

    def set(self, key: str, value: Any) -> None:
        if not self.enabled:
            return
            
        with self._lock:
            self._cache[key] = {
                'value': value,
                'timestamp': time.time()
            }
            logger.debug(f"Cache SET for key: {key}")

    def get_metrics(self) -> Dict[str, Any]:
        with self._lock:
            # Clean up expired entries before reporting size
            current_time = time.time()
            keys_to_delete = [k for k, v in self._cache.items() if current_time - v['timestamp'] >= self.ttl]
            for k in keys_to_delete:
                del self._cache[k]
                
            return {
                "enabled": self.enabled,
                "ttl_seconds": self.ttl,
                "hits": self.hits,
                "misses": self.misses,
                "size": len(self._cache)
            }
            
    def clear(self) -> None:
        with self._lock:
            self._cache.clear()
            self.hits = 0
            self.misses = 0

# Global singleton
cache = CacheManager()
