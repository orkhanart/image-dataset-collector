#!/usr/bin/env python3
"""Test script for Bing scraper - validates API and downloads sample images."""

import sys
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config_loader import ConfigLoader
from src.scrapers.bing import BingScraper
from src.models import ImageCategory
from src.utils.image_validator import ImageValidator
from src.utils.file_manager import FileManager


async def test_bing_scraper():
    """Test Bing scraper with sample queries."""
    print("=" * 70)
    print("Bing Image Search API - Test Script")
    print("=" * 70)

    # Load environment variables
    load_dotenv()

    # Load configuration
    config_dir = Path(__file__).parent / "config"
    loader = ConfigLoader(config_dir)

    print("\n1. Loading configuration...")
    cities = loader.load_cities()
    sources = loader.load_sources()
    search_terms = loader.load_search_terms()

    # Get Bing config
    bing_config = sources.get('bing')
    if not bing_config:
        print("   ✗ Bing configuration not found in sources.yaml")
        return 1

    print(f"   ✓ Bing config loaded")
    print(f"     Rate limit: {bing_config.get('rate_limit')}/hour")
    print(f"     Min resolution: {bing_config.get('min_width')}x{bing_config.get('min_height')}")

    # Check API key
    print("\n2. Validating API key...")
    scraper = BingScraper(bing_config)

    if not scraper.validate_api_key():
        print("   ✗ Bing API key not found in environment")
        print("     Set BING_API_KEY in .env file")
        return 1

    print("   ✓ API key found")

    # Select test city (Tbilisi)
    test_city = next((c for c in cities if c.name == "Tbilisi"), None)
    if not test_city:
        print("   ✗ Tbilisi not found in cities.yaml")
        return 1

    print(f"\n3. Testing with {test_city.name}, {test_city.country}")

    # Test category: old architecture
    test_category = ImageCategory.ARCHITECTURE_OLD
    keywords = loader.get_category_keywords(search_terms, test_category)

    print(f"   Category: {test_category.value}")
    print(f"   Keywords: {keywords[:3]}")

    # Initialize scraper
    async with scraper:
        print("\n4. Testing search (limit=10 images)...")

        try:
            results = await scraper.search(
                city=test_city,
                category=test_category,
                keywords=keywords[:2],  # Use first 2 keywords only
                limit=10
            )

            print(f"   ✓ Found {len(results)} images")

            if not results:
                print("   ⚠ No results found. Try different keywords or check API quota.")
                return 0

            # Display sample results
            print("\n5. Sample results:")
            for i, meta in enumerate(results[:3], 1):
                print(f"   {i}. {meta.resolution[0]}x{meta.resolution[1]} - {str(meta.url)[:60]}...")

            # Test download
            print("\n6. Testing download (first image)...")

            # Create test output directory
            output_dir = Path(__file__).parent / "test_output"
            output_dir.mkdir(exist_ok=True)

            test_image = results[0]
            output_path = output_dir / f"test_bing_{test_image.original_id}.jpg"

            success = await scraper.download(test_image, output_path)

            if success:
                print(f"   ✓ Downloaded to: {output_path}")

                # Validate image
                print("\n7. Validating downloaded image...")
                validator = ImageValidator(
                    min_width=bing_config.get('min_width', 1920),
                    min_height=bing_config.get('min_height', 1080)
                )

                if validator.is_valid_image(output_path):
                    info = validator.validate_and_get_info(output_path)
                    print(f"   ✓ Image is valid")
                    print(f"     Resolution: {info['width']}x{info['height']}")
                    print(f"     Megapixels: {info['megapixels']:.2f} MP")
                    print(f"     Format: {info['format']}")
                    print(f"     File size: {info['file_size_mb']:.2f} MB")
                    print(f"     Meets Full HD: {info['meets_full_hd']}")
                    print(f"     Meets 1000x1000: {info['meets_large_square']}")
                else:
                    print(f"   ✗ Image does not meet resolution requirements")
                    return 1

            else:
                print(f"   ✗ Download failed")
                return 1

            # Test get total results
            print("\n8. Testing total results estimate...")
            total = await scraper.get_total_results(
                test_city,
                test_category,
                keywords[:2]
            )
            print(f"   ✓ Estimated total: {total:,} images")

        except ValueError as e:
            print(f"   ✗ Error: {e}")
            return 1

        except Exception as e:
            print(f"   ✗ Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            return 1

    print("\n" + "=" * 70)
    print("✓ All Bing scraper tests passed!")
    print("=" * 70)
    print(f"\nTest image saved to: {output_dir}")
    print("\nNext steps:")
    print("  1. Check the downloaded image quality")
    print("  2. Test with other cities and categories")
    print("  3. Run full collection with desired limits")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(test_bing_scraper()))
