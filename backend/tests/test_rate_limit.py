import pytest

from app.middleware.sliding_window import SlidingWindowLimiter


@pytest.mark.asyncio
async def test_sliding_window_allows_under_limit():
    limiter = SlidingWindowLimiter()
    allowed, _ = await limiter.allow("test-key", limit=3, window_seconds=60)
    assert allowed


@pytest.mark.asyncio
async def test_sliding_window_blocks_over_limit():
    limiter = SlidingWindowLimiter()
    for _ in range(2):
        allowed, _ = await limiter.allow("burst-key", limit=2, window_seconds=60)
        assert allowed
    allowed, retry_after = await limiter.allow("burst-key", limit=2, window_seconds=60)
    assert not allowed
    assert retry_after >= 1