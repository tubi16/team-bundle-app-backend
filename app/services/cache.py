"""
Redis caching service for soil data.
"""

import json
import hashlib
from typing import Optional, Any
import redis
from redis.exceptions import ConnectionError, TimeoutError

from app.config import get_settings

settings = get_settings()


class CacheService:
    """Redis-based caching service."""
    
    def __init__(self):
        self._client: Optional[redis.Redis] = None
        self._connected = False
    
    def _get_client(self) -> Optional[redis.Redis]:
        """Get or create Redis client."""
        if self._client is None:
            try:
                self._client = redis.from_url(
                    settings.redis_url,
                    decode_responses=True,
                    socket_timeout=5,
                    socket_connect_timeout=5,
                )
                # Test connection
                self._client.ping()
                self._connected = True
            except (ConnectionError, TimeoutError, Exception):
                self._client = None
                self._connected = False
        return self._client
    
    def _generate_key(self, lat: float, lon: float) -> str:
        """Generate cache key from coordinates."""
        # Round to 4 decimal places for key stability
        key_data = f"soil:{round(lat, 4)}:{round(lon, 4)}"
        return key_data
    
    def get(self, lat: float, lon: float) -> Optional[dict]:
        """Get cached soil data for coordinates."""
        client = self._get_client()
        if not client:
            return None
        
        try:
            key = self._generate_key(lat, lon)
            cached = client.get(key)
            if cached:
                return json.loads(cached)
        except (ConnectionError, TimeoutError, Exception):
            pass
        
        return None
    
    def set(self, lat: float, lon: float, data: dict) -> bool:
        """Cache soil data for coordinates."""
        client = self._get_client()
        if not client:
            return False
        
        try:
            key = self._generate_key(lat, lon)
            client.setex(
                key,
                settings.cache_ttl,
                json.dumps(data)
            )
            return True
        except (ConnectionError, TimeoutError, Exception):
            return False
    
    def is_connected(self) -> bool:
        """Check if Redis is connected."""
        client = self._get_client()
        if not client:
            return False
        try:
            client.ping()
            return True
        except Exception:
            return False


# Singleton instance
cache_service = CacheService()
