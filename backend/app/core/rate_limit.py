import os
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by client IP or user ID."""

    def __init__(self, max_requests: int, window_seconds: float = 60.0, label: str = "requests"):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.label = label
        self.enforce_in_tests = False
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        if os.environ.get("PYTEST_CURRENT_TEST") and not self.enforce_in_tests:
            return
        now = time.monotonic()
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
