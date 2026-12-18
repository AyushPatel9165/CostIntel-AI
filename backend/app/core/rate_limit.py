import os
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from fastapi import HTTPException, Request, status

try:
    import redis
except ImportError:
    redis = None


class SlidingWindowRateLimiter:
    """Redis-backed sliding-window limiter with an in-memory fallback."""

    def __init__(self, max_requests: int, window_seconds: float = 60.0, label: str = "requests"):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.label = label
        self.enforce_in_tests = False
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._redis_client: Optional["redis.Redis"] = None
        self._redis_keys: set[str] = set()
        self._redis_available: bool = False

    def _init_redis(self, redis_url: str) -> bool:
        """Initialize Redis client. Returns True if successful."""
        if redis is None:
            return False
        try:
            self._redis_client = redis.Redis.from_url(
                redis_url,
                socket_connect_timeout=0.5,
                socket_timeout=0.5,
                decode_responses=True,
                health_check_interval=30,
            )
            # Test connection
            self._redis_client.ping()
            self._redis_available = True
            return True
        except Exception:
            self._redis_client = None
            self._redis_available = False
            return False

    def check(self, key: str) -> None:
        if os.environ.get("PYTEST_CURRENT_TEST") and not self.enforce_in_tests:
            return
        now = time.monotonic()
        redis_url = os.environ.get("REDIS_URL")
        if redis_url and redis is not None:
            if not self._redis_available:
                self._init_redis(redis_url)
            if self._redis_available and self._redis_client is not None:
                try:
                    redis_key = f"costintel:rate-limit:{self.label}:{key}"
                    self._redis_keys.add(redis_key)
                    allowed = self._redis_client.eval(
                        """
                        redis.call("ZREMRANGEBYSCORE", KEYS[1], "-inf", ARGV[1])
                        local count = redis.call("ZCARD", KEYS[1])
                        if count >= tonumber(ARGV[2]) then
                            return 0
                        end
                        redis.call("ZADD", KEYS[1], ARGV[3], ARGV[4])
                        redis.call("PEXPIRE", KEYS[1], ARGV[5])
                        return 1
                        """,
                        1,
                        redis_key,
                        str((time.time() - self.window_seconds) * 1000),
                        str(self.max_requests),
                        str(time.time_ns() // 1_000_000),
                        str(time.time_ns()),
                        str(int(self.window_seconds * 1000) + 1),
                    )
                    if not allowed:
                        raise HTTPException(
                            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                            detail=f"Rate limit exceeded for {self.label}. Please retry shortly.",
                        )
                    return
                except HTTPException:
                    raise
                except Exception:
                    # Redis error - mark unavailable and fall back to in-memory
                    self._redis_available = False
                    self._redis_client = None

        # In-memory fallback
        bucket = self._buckets[key]
        while bucket and (now - bucket[0]) > self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for {self.label}. Please retry shortly.",
            )
        bucket.append(now)

    def clear(self) -> None:
        self._buckets.clear()
        if self._redis_client is not None and self._redis_keys:
            try:
                self._redis_client.delete(*self._redis_keys)
            except Exception:
                pass
            finally:
                self._redis_keys.clear()

    def is_using_redis(self) -> bool:
        """Check if Redis backend is currently active."""
        return self._redis_available


def client_ip_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


login_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60.0, label="login")
register_limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=60.0, label="register")
upload_limiter = SlidingWindowRateLimiter(max_requests=15, window_seconds=60.0, label="upload")
chat_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60.0, label="chat")
knowledge_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60.0, label="knowledge")
