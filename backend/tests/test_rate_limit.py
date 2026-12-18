import pytest
from fastapi import HTTPException
from unittest.mock import MagicMock, patch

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


def test_rate_limiter_uses_redis_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that Redis backend is used when REDIS_URL is set and Redis is reachable."""
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60, label="test-redis")
    
    # Mock Redis client
    mock_redis = MagicMock()
    mock_redis.ping.return_value = True
    mock_redis.eval.return_value = 1  # allowed
    
    with patch("redis.Redis.from_url", return_value=mock_redis):
        limiter.check("client-c")
        limiter.check("client-c")
        
        # Verify Redis was called
        assert mock_redis.eval.call_count == 2
        assert limiter.is_using_redis() is True
        
        # Third call should be rate limited
        mock_redis.eval.return_value = 0  # not allowed
        with pytest.raises(HTTPException) as exc:
            limiter.check("client-c")
        assert exc.value.status_code == 429


def test_rate_limiter_falls_back_to_memory_on_redis_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test fallback to in-memory when Redis fails after initially working."""
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    
    limiter = SlidingWindowRateLimiter(max_requests=1, window_seconds=60, label="test-fallback")
    
    # Mock Redis that works initially then fails
    mock_redis = MagicMock()
    mock_redis.ping.return_value = True
    mock_redis.eval.side_effect = [1, Exception("Connection lost")]
    
    with patch("redis.Redis.from_url", return_value=mock_redis):
        # First call works via Redis
        limiter.check("client-d")
        assert limiter.is_using_redis() is True
        
        # Second call fails, should fall back to in-memory
        limiter.check("client-d")  # This uses in-memory now (first in-memory call)
        
        # Third call should be rate limited by in-memory
        with pytest.raises(HTTPException) as exc:
            limiter.check("client-d")
        assert exc.value.status_code == 429
        assert limiter.is_using_redis() is False


def test_rate_limiter_clear_resets_redis_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that clear() removes Redis keys."""
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    
    limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=60, label="test-clear")
    
    mock_redis = MagicMock()
    mock_redis.ping.return_value = True
    mock_redis.eval.return_value = 1
    mock_redis.delete.return_value = 1
    
    with patch("redis.Redis.from_url", return_value=mock_redis):
        limiter.check("client-e")
        limiter.check("client-e")
        limiter.clear()
        
        # Verify delete was called with the tracked keys
        mock_redis.delete.assert_called_once()
        args = mock_redis.delete.call_args[0]
        assert any("costintel:rate-limit:test-clear:client-e" in str(arg) for arg in args)
