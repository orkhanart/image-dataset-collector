#!/usr/bin/env python3
"""Quick test script to verify configuration loading works."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.config_loader import ConfigLoader
from src.models import ImageCategory


def main():
    """Test configuration loading."""
    print("=" * 60)
    print("Testing Configuration Loader")
    print("=" * 60)

    config_dir = Path(__file__).parent / "config"
    loader = ConfigLoader(config_dir)

    # Test cities loading
    print("\n1. Loading cities...")
    try:
        cities = loader.load_cities()
        print(f"   ✓ Loaded {len(cities)} cities")
        for city in cities:
            print(f"     - {city.name}, {city.country}")
            print(f"       Coords: ({city.coordinates.lat}, {city.coordinates.lon})")
            print(f"       Search terms: {city.search_terms['en']}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return 1

    # Test sources loading
    print("\n2. Loading sources...")
    try:
        sources = loader.load_sources()
        print(f"   ✓ Loaded {len(sources)} sources")
        for source_name, config in sources.items():
            status = "enabled" if config.get('enabled') else "disabled"
            print(f"     - {source_name}: {status}")
            print(f"       Rate limit: {config.get('rate_limit')}/hour")
            print(f"       Min resolution: {config.get('min_width')}x{config.get('min_height')}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return 1

    # Test search terms loading
    print("\n3. Loading search terms...")
    try:
        search_terms = loader.load_search_terms()
        print(f"   ✓ Loaded search terms for {len(search_terms)} categories")
        for category_name, config in search_terms.items():
            keywords = config.get('keywords', [])
            print(f"     - {category_name}: {len(keywords)} keywords")
            print(f"       Example: {keywords[:3]}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return 1

    # Test environment variable validation
    print("\n4. Checking API keys in environment...")
    availability = loader.validate_env_vars(sources)
    for source_name, available in availability.items():
        status = "✓ Available" if available else "✗ Missing"
        print(f"     {status}: {source_name}")

    enabled = loader.get_enabled_sources(sources)
    print(f"\n   Enabled sources: {enabled if enabled else 'None (add API keys to .env)'}")

    # Test category keyword retrieval
    print("\n5. Testing category keyword retrieval...")
    try:
        keywords = loader.get_category_keywords(search_terms, ImageCategory.ARCHITECTURE_OLD)
        print(f"   ✓ architecture_old keywords: {keywords[:3]}...")

        excludes = loader.get_category_excludes(search_terms, ImageCategory.ARCHITECTURE_OLD)
        print(f"   ✓ architecture_old excludes: {excludes}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return 1

    print("\n" + "=" * 60)
    print("✓ All configuration tests passed!")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
