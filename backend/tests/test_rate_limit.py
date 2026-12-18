import pytest
from fastapi import HTTPException

from app.core.rate_limit import SlidingWindowRateLimiter


def test_rate_limiter_falls_back_when_redis_url_is_absent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    limiter = SlidingWindowRateLimiter(max_requests=1, window_seconds=60)

    limiter.check("client-a")
    with pytest.raises(HTTPException) as exc:
        limiter.check("client-a")

    assert exc.value.status_code == 429


def test_rate_limiter_fallback_recovers_when_redis_url_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:1")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    limiter = SlidingWindowRateLimiter(max_requests=1, window_seconds=60)

    limiter.check("client-b")
    with pytest.raises(HTTPException) as exc:
        limiter.check("client-b")

    assert exc.value.status_code == 429
