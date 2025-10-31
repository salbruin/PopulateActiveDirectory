"""
Redis cache management
"""
import json
import pickle
from typing import Any, Optional
import redis.asyncio as redis
from .logging import get_logger

logger = get_logger(__name__)


class RedisCache:
    """Redis cache manager"""

    def __init__(self, redis_url: str, default_ttl: int = 3600):
        self.redis_url = redis_url
        self.default_ttl = default_ttl
        self.client: Optional[redis.Redis] = None

    async def connect(self):
        """Connect to Redis"""
        try:
            self.client = await redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=False,
                socket_connect_timeout=5,
            )
            # Test connection
            await self.client.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise

    async def disconnect(self):
        """Disconnect from Redis"""
        if self.client:
            await self.client.close()
            logger.info("Redis connection closed")

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            value = await self.client.get(key)
            if value:
                # Try to deserialize as JSON first, then pickle
                try:
                    return json.loads(value)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    return pickle.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        use_pickle: bool = False,
    ) -> bool:
        """Set value in cache"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            if use_pickle:
                serialized = pickle.dumps(value)
            else:
                serialized = json.dumps(value)

            expire_time = ttl if ttl is not None else self.default_ttl

            await self.client.set(key, serialized, ex=expire_time)
            return True
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            await self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            return bool(await self.client.exists(key))
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {e}")
            return False

    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration time for key"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            await self.client.expire(key, ttl)
            return True
        except Exception as e:
            logger.error(f"Cache expire error for key {key}: {e}")
            return False

    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment integer value"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            return await self.client.incrby(key, amount)
        except Exception as e:
            logger.error(f"Cache increment error for key {key}: {e}")
            return None

    async def get_many(self, keys: list[str]) -> dict[str, Any]:
        """Get multiple values from cache"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            values = await self.client.mget(keys)
            result = {}
            for key, value in zip(keys, values):
                if value:
                    try:
                        result[key] = json.loads(value)
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        result[key] = pickle.loads(value)
            return result
        except Exception as e:
            logger.error(f"Cache get_many error: {e}")
            return {}

    async def set_many(self, mapping: dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set multiple values in cache"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            async with self.client.pipeline(transaction=True) as pipe:
                for key, value in mapping.items():
                    serialized = json.dumps(value)
                    expire_time = ttl if ttl is not None else self.default_ttl
                    pipe.set(key, serialized, ex=expire_time)
                await pipe.execute()
            return True
        except Exception as e:
            logger.error(f"Cache set_many error: {e}")
            return False

    async def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern"""
        if not self.client:
            raise RuntimeError("Redis not connected")

        try:
            keys = []
            async for key in self.client.scan_iter(match=pattern):
                keys.append(key)

            if keys:
                await self.client.delete(*keys)
                return len(keys)
            return 0
        except Exception as e:
            logger.error(f"Cache clear_pattern error for pattern {pattern}: {e}")
            return 0


# Global cache instance
_cache: Optional[RedisCache] = None


def init_cache(redis_url: str, default_ttl: int = 3600) -> RedisCache:
    """Initialize global cache instance"""
    global _cache
    _cache = RedisCache(redis_url, default_ttl)
    return _cache


def get_cache() -> RedisCache:
    """Get global cache instance"""
    if _cache is None:
        raise RuntimeError("Cache not initialized")
    return _cache
