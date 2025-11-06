#!/usr/bin/env python3
"""Simple end-to-end test of download functionality."""

import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))

from src.config_loader import ConfigLoader
from src.scrapers.bing import BingScraper
from src.models import ImageCategory
from src.utils.image_validator import ImageValidator
from src.utils.file_manager import FileManager

load_dotenv()

async def test_download():
    """Test full download workflow."""
    print("="*70)
    print("Full Download Test")
    print("="*70)

    # Load config
    loader = ConfigLoader(Path("config"))
    cities = loader.load_cities()
    sources = loader.load_sources()
    search_terms = loader.load_search_terms()

    # Get Tbilisi
    tbilisi = cities[0]
    print(f"\nCity: {tbilisi.name}")

    # Get keywords
    keywords = loader.get_category_keywords(search_terms, ImageCategory.ARCHITECTURE_OLD)
    print(f"Keywords: {keywords[:2]}")

    # Create scraper
    bing_config = sources['bing']
    scraper = BingScraper(bing_config)

    print(f"\n1. Searching for images...")
    async with scraper:
        results = await scraper.search(
            city=tbilisi,
            category=ImageCategory.ARCHITECTURE_OLD,
            keywords=keywords[:2],
            limit=3
        )

        print(f"✓ Found {len(results)} images")

        if not results:
            print("No results - check API key or try different keywords")
            return

        # Show results
        for i, meta in enumerate(results, 1):
            print(f"\n{i}. Resolution: {meta.resolution[0]}x{meta.resolution[1]}")
            print(f"   URL: {str(meta.url)[:60]}...")

        # Download first image
        print(f"\n2. Downloading first image...")
        output_dir = Path("test_output")
        output_dir.mkdir(exist_ok=True)

        meta = results[0]
        output_path = output_dir / f"test_{meta.original_id}.jpg"

        success = await scraper.download(meta, output_path)

        if success:
            print(f"✓ Downloaded to: {output_path}")

            # Validate
            validator = ImageValidator(min_width=1920, min_height=1080)
            if validator.is_valid_image(output_path):
                info = validator.validate_and_get_info(output_path)
                print(f"✓ Valid image:")
                print(f"  Resolution: {info['width']}x{info['height']}")
                print(f"  Megapixels: {info['megapixels']:.2f} MP")
                print(f"  Format: {info['format']}")
                print(f"  File size: {info['file_size_mb']:.2f} MB")
            else:
                print(f"✗ Image doesn't meet resolution requirements")
        else:
            print(f"✗ Download failed")

    print("\n" + "="*70)
    print("✓ Test complete!")
    print("="*70)

if __name__ == "__main__":
    asyncio.run(test_download())
