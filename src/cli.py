"""Command-line interface for image dataset collector."""

import click
import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

from src.config_loader import ConfigLoader
from src.models import ImageCategory
from src.scrapers.bing import BingScraper
from src.scrapers.unsplash import UnsplashScraper
from src.download_manager import DownloadManager


@click.command()
@click.option(
    '--cities',
    default='all',
    help='Comma-separated city names or "all" (default: all)'
)
@click.option(
    '--sources',
    default='bing',
    help='Comma-separated sources: bing, unsplash, or "all" (default: bing)'
)
@click.option(
    '--categories',
    default='all',
    help='Comma-separated categories: architecture_old, architecture_new, sketches, satellite, or "all" (default: all)'
)
@click.option(
    '--limit',
    default=100,
    type=int,
    help='Maximum images per source per category (default: 100)'
)
@click.option(
    '--output-dir',
    default='./datasets',
    type=click.Path(),
    help='Output directory for datasets (default: ./datasets)'
)
@click.option(
    '--config-dir',
    default='./config',
    type=click.Path(),
    help='Configuration directory (default: ./config)'
)
@click.option(
    '--validate-only',
    is_flag=True,
    help='Only validate API keys and configurations, do not download'
)
def main(cities, sources, categories, limit, output_dir, config_dir, validate_only):
    """
    Image Dataset Collector - Download high-resolution images for AI training.

    Examples:
        # Download 10 architecture images from Tbilisi using Bing
        python -m src.cli --cities Tbilisi --sources bing --limit 10

        # Download from all cities, all sources, limit 100 per source
        python -m src.cli --cities all --sources all --limit 100

        # Download only old architecture from Baku
        python -m src.cli --cities Baku --categories architecture_old --limit 50
    """
    # Load environment variables
    load_dotenv()

    print("=" * 80)
    print("Image Dataset Collector")
    print("=" * 80)

    # Load configurations
    print("\n1. Loading configurations...")
    try:
        loader = ConfigLoader(Path(config_dir))
        all_cities = loader.load_cities()
        source_configs = loader.load_sources()
        search_terms_config = loader.load_search_terms()
        print(f"   ✓ Loaded {len(all_cities)} cities")
        print(f"   ✓ Loaded {len(source_configs)} source configurations")
    except Exception as e:
        print(f"   ✗ Error loading configurations: {e}")
        return 1

    # Parse city filter
    if cities.lower() == 'all':
        selected_cities = all_cities
    else:
        city_names = [c.strip() for c in cities.split(',')]
        selected_cities = [c for c in all_cities if c.name in city_names]

    if not selected_cities:
        print(f"   ✗ No cities found matching: {cities}")
        return 1

    print(f"   Selected cities: {', '.join(c.name for c in selected_cities)}")

    # Parse category filter
    if categories.lower() == 'all':
        selected_categories = list(ImageCategory)
    else:
        cat_names = [c.strip() for c in categories.split(',')]
        selected_categories = []
        for cat_name in cat_names:
            try:
                selected_categories.append(ImageCategory(cat_name))
            except ValueError:
                print(f"   ⚠ Invalid category: {cat_name}")

    if not selected_categories:
        print(f"   ✗ No valid categories selected")
        return 1

    print(f"   Selected categories: {', '.join(c.value for c in selected_categories)}")

    # Parse source filter and initialize scrapers
    print("\n2. Initializing scrapers...")
    scrapers = {}

    if sources.lower() == 'all' or 'bing' in sources.lower():
        if source_configs.get('bing', {}).get('enabled', False):
            try:
                bing_scraper = BingScraper(source_configs['bing'])
                if bing_scraper.validate_api_key():
                    scrapers['bing'] = bing_scraper
                    print("   ✓ Bing scraper initialized")
                else:
                    print("   ✗ Bing API key invalid or missing")
            except Exception as e:
                print(f"   ✗ Bing scraper error: {e}")

    if sources.lower() == 'all' or 'unsplash' in sources.lower():
        if source_configs.get('unsplash', {}).get('enabled', False):
            try:
                unsplash_scraper = UnsplashScraper(source_configs['unsplash'])
                if unsplash_scraper.validate_api_key():
                    scrapers['unsplash'] = unsplash_scraper
                    print("   ✓ Unsplash scraper initialized")
                else:
                    print("   ✗ Unsplash access key invalid or missing")
            except Exception as e:
                print(f"   ✗ Unsplash scraper error: {e}")

    if not scrapers:
        print("   ✗ No valid scrapers available")
        print("   Hint: Check API keys in .env file")
        return 1

    # Validate only mode
    if validate_only:
        print("\n" + "=" * 80)
        print("✓ Validation complete")
        print("=" * 80)
        print(f"\nReady to download:")
        print(f"  Cities: {len(selected_cities)}")
        print(f"  Categories: {len(selected_categories)}")
        print(f"  Sources: {', '.join(scrapers.keys())}")
        print(f"  Max images per source: {limit}")
        print(f"  Estimated total: {len(selected_cities) * len(selected_categories) * len(scrapers) * limit}")
        return 0

    # Prepare keywords by category
    keywords_by_category = {}
    for category in selected_categories:
        keywords = loader.get_category_keywords(search_terms_config, category)
        keywords_by_category[category] = keywords[:3]  # Use first 3 keywords

    # Create download manager
    print("\n3. Initializing download manager...")
    manager = DownloadManager(
        scrapers=scrapers,
        output_dir=Path(output_dir),
        min_width=1920,
        min_height=1080,
        min_either_dimension=1000
    )
    print(f"   ✓ Output directory: {Path(output_dir).resolve()}")

    # Run downloads
    print("\n4. Starting downloads...")
    print("=" * 80)

    async def run_downloads():
        """Run download process."""
        all_stats = []

        for city in selected_cities:
            city_stats = await manager.download_for_city(
                city=city,
                categories=selected_categories,
                keywords_by_category=keywords_by_category,
                limit_per_source=limit,
                progress_callback=lambda msg: print(msg)
            )
            all_stats.append(city_stats)

        return all_stats

    # Run async downloads
    try:
        async def run_with_scrapers():
            # Open all scraper sessions
            for scraper in scrapers.values():
                await scraper.__aenter__()

            try:
                stats = await run_downloads()
                return stats
            finally:
                # Close all scraper sessions
                for scraper in scrapers.values():
                    try:
                        await scraper.__aexit__(None, None, None)
                    except Exception:
                        pass

        stats = asyncio.run(run_with_scrapers())

    except KeyboardInterrupt:
        print("\n\n⚠ Download interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\n✗ Error during download: {e}")
        import traceback
        traceback.print_exc()
        return 1

    # Print final summary
    print("\n" + "=" * 80)
    print("✓ Download Complete!")
    print("=" * 80)

    total_images = sum(s['total_images'] for s in stats)
    print(f"\nTotal images downloaded: {total_images}")
    print(f"\nBy city:")
    for city_stat in stats:
        print(f"  {city_stat['city']}: {city_stat['total_images']} images")

    print(f"\nDataset location: {Path(output_dir).resolve()}")

    return 0


if __name__ == '__main__':
    exit(main())
