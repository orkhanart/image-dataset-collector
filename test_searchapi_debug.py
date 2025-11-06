#!/usr/bin/env python3
"""Debug SearchAPI.io response format."""

import asyncio
import aiohttp
import os
import json
from dotenv import load_dotenv

load_dotenv()

async def test_searchapi():
    """Test and show SearchAPI.io response structure."""
    api_key = os.getenv('BING_API_KEY')

    url = "https://www.searchapi.io/api/v1/search"
    params = {
        'engine': 'bing_images',
        'q': 'Tbilisi architecture',
        'api_key': api_key,
        'num': 3,
        'size': 'large',
        'min_size': '1920x1080'
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as response:
            if response.status == 200:
                data = await response.json()

                # Print first image structure
                images = data.get('images', [])
                if images:
                    print("First image structure:")
                    print(json.dumps(images[0], indent=2))
            else:
                text = await response.text()
                print(f"Error: {text}")

asyncio.run(test_searchapi())
