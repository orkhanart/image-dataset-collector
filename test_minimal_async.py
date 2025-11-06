#!/usr/bin/env python3
"""Minimal async test to find the hanging issue."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

print("1. Testing imports...")
from src.utils.rate_limiter import RateLimiter
print("✓ rate_limiter imported")

async def test_rate_limiter():
    """Test rate limiter."""
    print("\n2. Testing rate limiter...")
    limiter = RateLimiter(1000)
    print("✓ Rate limiter created")

    print("3. Testing acquire...")
    await limiter.acquire()
    print("✓ Acquired token")

print("4. Running async test...")
asyncio.run(test_rate_limiter())
print("✓ Test complete!")
