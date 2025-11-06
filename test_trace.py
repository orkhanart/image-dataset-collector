#!/usr/bin/env python3
"""Trace where the code hangs."""

import asyncio
import aiohttp
import os
from dotenv import load_dotenv

load_dotenv()

async def test():
    print("TRACE 1: Starting")
    api_key = os.getenv('BING_API_KEY')
    print(f"TRACE 2: Got API key: {api_key[:10]}")

    url = "https://www.searchapi.io/api/v1/search"
    params = {
        'engine': 'bing_images',
        'q': 'Tbilisi architecture',
        'api_key': api_key,
        'num': 3,
    }

    print("TRACE 3: Creating session")
    session = aiohttp.ClientSession()
    print("TRACE 4: Session created")

    try:
        print("TRACE 5: Making request")
        response = await session.get(url, params=params)
        print(f"TRACE 6: Got response: {response.status}")

        data = await response.json()
        print(f"TRACE 7: Parsed JSON, keys: {list(data.keys())}")

        images = data.get('images', [])
        print(f"TRACE 8: Found {len(images)} images")

        await response.release()
        print("TRACE 9: Released response")

    finally:
        print("TRACE 10: Closing session")
        await session.close()
        print("TRACE 11: Done")

print("TRACE 0: Calling asyncio.run")
asyncio.run(test())
print("TRACE 12: Complete")
