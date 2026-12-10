import json
import logging
from typing import Any, Optional

import redis

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class CacheClient:
    """Redis cache wrapper with graceful fallback when Redis is unavailable."""

    def __init__(self, redis_url: str) -> None:
        self._redis_url = redis_url
        self._client: Optional[redis.Redis] = None
        self._memory_fallback: dict[str, str] = {}
        self._warned = False

    def _get_client(self) -> Optional[redis.Redis]:
        if self._client is not None:
            return self._client
        try:
            client = redis.from_url(
                self._redis_url,
                decode_responses=True,
                socket_connect_timeout=1.0,
                socket_timeout=1.0,
            )
            client.ping()
            self._client = client
            return self._client
        except Exception as exc:
            if not self._warned:
                logger.warning("Redis unavailable (%s); using in-memory fallback cache.", exc)
                self._warned = True
            return None

    def ping(self) -> bool:
        client = self._get_client()
        if client is None:
            return False
        try:
            return bool(client.ping())
        except Exception:
            return False

    def get_json(self, key: str) -> Optional[Any]:
        client = self._get_client()
        try:
            raw = client.get(key) if client else self._memory_fallback.get(key)
            if raw is None:
                return None
            return json.loads(raw)
        except Exception as exc:
            logger.debug("Cache get error for %s: %s", key, exc)
            return None

    def set_json(self, key: str, value: Any, ttl_seconds: int = 3600) -> None:
        payload = json.dumps(value)
        client = self._get_client()
        try:
            if client:
                client.setex(key, ttl_seconds, payload)
            else:
                self._memory_fallback[key] = payload
        except Exception as exc:
            logger.debug("Cache set error for %s: %s", key, exc)

    def delete(self, key: str) -> None:
        client = self._get_client()
        try:
            if client:
                client.delete(key)
            else:
                self._memory_fallback.pop(key, None)
        except Exception as exc:
            logger.debug("Cache delete error for %s: %s", key, exc)

    def delete_pattern(self, pattern: str) -> None:
        """Invalidate all keys matching a glob pattern."""
        client = self._get_client()
        try:
            if client:
                keys = list(client.scan_iter(match=pattern, count=100))
                if keys:
                    client.delete(*keys)
            else:
                prefix = pattern.rstrip("*")
                to_delete = [k for k in self._memory_fallback if k.startswith(prefix)]
                for k in to_delete:
                    del self._memory_fallback[k]
        except Exception as exc:
            logger.debug("Cache pattern delete error for %s: %s", pattern, exc)


cache_client = CacheClient(settings.REDIS_URL)

