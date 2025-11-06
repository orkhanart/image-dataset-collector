#!/usr/bin/env python3
"""Debug version of scraper test with detailed output."""

import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))

from src.config_loader import ConfigLoader
from src.scrapers.bing import BingScraper
from src.models import ImageCategory

load_dotenv()

async def test():
    print("1. Loading config...")
    loader = ConfigLoader(Path("config"))
    cities = loader.load_cities()
    sources = loader.load_sources()
    search_terms = loader.load_search_terms()
    print("✓ Config loaded")

    print("\n2. Creating scraper...")
    scraper = BingScraper(sources['bing'])
    print(f"✓ Scraper created (use_searchapi={scraper.use_searchapi})")

    print("\n3. Opening session...")
    await scraper.__aenter__()
    print("✓ Session opened")

    try:
        print("\n4. Searching...")
        tbilisi = cities[0]
        keywords = loader.get_category_keywords(search_terms, ImageCategory.ARCHITECTURE_OLD)[:2]

        print(f"   City: {tbilisi.name}")
        print(f"   Keywords: {keywords}")
        print(f"   Calling search method...")

        results = await scraper.search(
            city=tbilisi,
            category=ImageCategory.ARCHITECTURE_OLD,
            keywords=keywords,
            limit=3
        )

        print(f"✓ Search complete: {len(results)} results")

        for i, r in enumerate(results, 1):
            print(f"   {i}. {r.resolution}")

    finally:
        print("\n5. Closing session...")
        await scraper.__aexit__(None, None, None)
        print("✓ Session closed")

    print("\n✓ All done!")

if __name__ == "__main__":
    print("Starting test...\n")
    asyncio.run(test())
