#!/usr/bin/env python3
"""Quick test of SearchAPI.io connection."""

import asyncio
import aiohttp
import os
from dotenv import load_dotenv

load_dotenv()

async def test_searchapi():
    """Test SearchAPI.io Bing Images endpoint."""
    api_key = os.getenv('BING_API_KEY')

    if not api_key:
        print("✗ BING_API_KEY not found in .env")
        return

    print(f"✓ API key found: {api_key[:10]}...")

    url = "https://www.searchapi.io/api/v1/search"
    params = {
        'engine': 'bing_images',
        'q': 'Tbilisi architecture',
        'api_key': api_key,
        'num': 5,
        'size': 'large',
        'min_size': '1920x1080'
    }

    print("\nTesting SearchAPI.io...")
    print(f"Query: {params['q']}")

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as response:
            print(f"Status: {response.status}")

            if response.status == 200:
                data = await response.json()
                images = data.get('images', [])

                print(f"✓ Found {len(images)} images")

                for i, img in enumerate(images[:3], 1):
                    title = img.get('title', 'No title')
                    original_obj = img.get('original', {})
                    if isinstance(original_obj, dict):
                        url = original_obj.get('link', 'No URL')
                        width = original_obj.get('width', '?')
                        height = original_obj.get('height', '?')
                    else:
                        url = str(original_obj)
                        width = height = '?'

                    print(f"\n{i}. {title[:50]}")
                    print(f"   Resolution: {width} x {height}")
                    print(f"   URL: {url[:60]}...")

            else:
                text = await response.text()
                print(f"✗ Error: {text[:200]}")

asyncio.run(test_searchapi())
