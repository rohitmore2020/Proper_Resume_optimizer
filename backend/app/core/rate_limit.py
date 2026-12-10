import time
from collections import defaultdict
from typing import Callable

from fastapi import HTTPException, Request, status

from app.core.redis_client import cache_client

_memory_buckets: dict[str, list[float]] = defaultdict(list)


def rate_limit(max_requests: int = 30, window_seconds: int = 60) -> Callable:
    """FastAPI dependency for endpoint rate limiting (Redis-backed with in-memory fallback)."""

    def _dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        route_key = f"rl:{request.url.path}:{client_ip}"
        client = cache_client._get_client()

        if client is not None:
            try:
                current = client.incr(route_key)
                if current == 1:
                    client.expire(route_key, window_seconds)
                if current > max_requests:
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Rate limit exceeded. Please try again shortly.",
                    )
                return
            except HTTPException:
                raise
            except Exception:
                pass

        now = time.time()
        bucket = [t for t in _memory_buckets[route_key] if now - t < window_seconds]
        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again shortly.",
            )
        bucket.append(now)
        _memory_buckets[route_key] = bucket

    return _dependency

