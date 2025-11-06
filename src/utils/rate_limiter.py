"""Rate limiter implementation using token bucket algorithm."""

import time
import asyncio
from collections import deque
from typing import Optional


class RateLimiter:
    """
    Token bucket rate limiter for API requests.

    Ensures requests don't exceed a specified rate limit.
    """

    def __init__(self, requests_per_hour: int, burst_size: Optional[int] = None):
        """
        Initialize rate limiter.

        Args:
            requests_per_hour: Maximum requests allowed per hour (must be > 0)
            burst_size: Maximum burst size (defaults to requests_per_hour // 10)

        Raises:
            ValueError: If requests_per_hour is <= 0
        """
        if requests_per_hour <= 0:
            raise ValueError(
                f"requests_per_hour must be positive, got {requests_per_hour}"
            )

        self.rate = requests_per_hour / 3600.0  # Requests per second
        self.burst_size = burst_size or max(10, requests_per_hour // 10)
        self.tokens = float(self.burst_size)
        self.last_update = time.monotonic()
        self.requests = deque(maxlen=requests_per_hour)
        self._lock = asyncio.Lock()

    async def acquire(self):
        """
        Acquire permission to make a request.

        Blocks if rate limit would be exceeded.
        """
        async with self._lock:
            now = time.monotonic()

            # Add tokens based on time elapsed
            time_passed = now - self.last_update
            self.tokens = min(
                self.burst_size,
                self.tokens + time_passed * self.rate
            )
            self.last_update = now

            # If no tokens available, wait
            if self.tokens < 1:
                wait_time = (1 - self.tokens) / self.rate
                await asyncio.sleep(wait_time)
                self.tokens = 1
                self.last_update = time.monotonic()

            # Consume token
            self.tokens -= 1
            self.requests.append(now)

    def get_current_rate(self) -> float:
        """
        Get current requests per hour.

        Returns:
            Current rate (requests per hour)
        """
        now = time.monotonic()
        hour_ago = now - 3600

        # Count requests in last hour
        recent_requests = [r for r in self.requests if r > hour_ago]
        return len(recent_requests)

    def time_until_available(self) -> float:
        """
        Get time in seconds until next request can be made.

        Returns:
            Seconds to wait (0 if available now)
        """
        if self.tokens >= 1:
            return 0.0

        return (1 - self.tokens) / self.rate

    def reset(self):
        """Reset the rate limiter to initial state."""
        self.tokens = float(self.burst_size)
        self.last_update = time.monotonic()
        self.requests.clear()


class MultiRateLimiter:
    """
    Manage multiple rate limiters (e.g., per-source limits).
    """

    def __init__(self):
        """Initialize multi-rate limiter."""
        self.limiters: dict[str, RateLimiter] = {}

    def add_limiter(self, name: str, requests_per_hour: int):
        """
        Add a rate limiter.

        Args:
            name: Limiter name (e.g., source name)
            requests_per_hour: Rate limit
        """
        self.limiters[name] = RateLimiter(requests_per_hour)

    async def acquire(self, name: str):
        """
        Acquire permission for a specific limiter.

        Args:
            name: Limiter name

        Raises:
            KeyError: If limiter not found
        """
        if name not in self.limiters:
            raise KeyError(f"Rate limiter '{name}' not found")

        await self.limiters[name].acquire()

    def get_limiter(self, name: str) -> Optional[RateLimiter]:
        """
        Get a specific rate limiter.

        Args:
            name: Limiter name

        Returns:
            RateLimiter instance or None
        """
        return self.limiters.get(name)
