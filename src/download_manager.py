"""Download manager - orchestrates image collection from multiple sources."""

import asyncio
from pathlib import Path
from typing import Dict, List
from datetime import datetime

from src.models import City, ImageCategory, ImageMetadata
from src.scrapers.base import BaseScraper
from src.utils.image_validator import ImageValidator
from src.utils.deduplicator import Deduplicator
from src.utils.file_manager import FileManager


class DownloadManager:
    """
    Orchestrates image downloading from multiple sources.

    Handles:
    - Running multiple scrapers in parallel
    - Image validation and deduplication
    - File organization
    - Metadata tracking
    - Progress reporting
    """

    def __init__(
        self,
        scrapers: Dict[str, BaseScraper],
        output_dir: Path,
        min_width: int = 1920,
        min_height: int = 1080,
        min_either_dimension: int = 1000
    ):
        """
        Initialize download manager.

        Args:
            scrapers: Dictionary of source name -> scraper instance
            output_dir: Base output directory
            min_width: Minimum image width
            min_height: Minimum image height
            min_either_dimension: Alternative minimum (both dimensions)
        """
        self.scrapers = scrapers
        self.file_manager = FileManager(output_dir)
        self.validator = ImageValidator(min_width, min_height, min_either_dimension)

        # Statistics
        self.stats = {
            'total_searched': 0,
            'total_downloaded': 0,
            'total_validated': 0,
            'total_duplicates': 0,
            'total_failed': 0,
            'by_source': {}
        }

    async def download_for_city(
        self,
        city: City,
        categories: List[ImageCategory],
        keywords_by_category: Dict[ImageCategory, List[str]],
        limit_per_source: int,
        progress_callback=None
    ) -> Dict:
        """
        Download images for a city across all categories.

        Args:
            city: City object
            categories: List of categories to download
            keywords_by_category: Keywords for each category
            limit_per_source: Max images per source per category
            progress_callback: Optional callback(message: str)

        Returns:
            Statistics dictionary
        """
        city_stats = {
            'city': city.name,
            'categories': {},
            'total_images': 0
        }

        for category in categories:
            if progress_callback:
                progress_callback(f"\n{'='*70}")
                progress_callback(f"Processing: {city.name} - {category.value}")
                progress_callback(f"{'='*70}")

            keywords = keywords_by_category.get(category, [])

            category_stats = await self.download_category(
                city=city,
                category=category,
                keywords=keywords,
                limit_per_source=limit_per_source,
                progress_callback=progress_callback
            )

            city_stats['categories'][category.value] = category_stats
            city_stats['total_images'] += category_stats['downloaded']

        return city_stats

    async def download_category(
        self,
        city: City,
        category: ImageCategory,
        keywords: List[str],
        limit_per_source: int,
        progress_callback=None
    ) -> Dict:
        """
        Download images for a specific city/category combination.

        Args:
            city: City object
            category: Image category
            keywords: Search keywords
            limit_per_source: Max images per source
            progress_callback: Optional callback

        Returns:
            Category statistics
        """
        # Initialize deduplicator for this category
        deduplicator = Deduplicator()

        # Load existing hashes if resuming
        dedup_state_file = self.file_manager.get_dedup_state_file(city, category)
        if dedup_state_file.exists():
            try:
                deduplicator.load_state(dedup_state_file)
                if progress_callback:
                    stats = deduplicator.get_stats()
                    progress_callback(f"  Loaded {stats['total_hashes']} existing image hashes")
            except Exception:
                pass

        # Get output directory
        output_dir = self.file_manager.get_output_dir(city, category)

        # Search all sources in parallel
        if progress_callback:
            progress_callback(f"\n1. Searching sources...")

        search_results = await self._search_all_sources(
            city=city,
            category=category,
            keywords=keywords,
            limit=limit_per_source,
            progress_callback=progress_callback
        )

        # Download and validate images
        if progress_callback:
            progress_callback(f"\n2. Downloading and validating images...")

        successful_metadata = await self._download_and_validate(
            metadata_list=search_results,
            output_dir=output_dir,
            deduplicator=deduplicator,
            progress_callback=progress_callback
        )

        # Save metadata CSV
        if successful_metadata:
            metadata_file = self.file_manager.get_metadata_file(city, category)
            self.file_manager.save_metadata_csv(
                successful_metadata,
                metadata_file,
                append=True
            )

        # Save deduplication state
        deduplicator.save_state(dedup_state_file)

        # Calculate statistics
        stats = {
            'searched': len(search_results),
            'downloaded': len(successful_metadata),
            'failed': len(search_results) - len(successful_metadata),
            'by_source': {}
        }

        # Count by source
        for meta in search_results:
            source = meta.source
            if source not in stats['by_source']:
                stats['by_source'][source] = {'searched': 0, 'downloaded': 0}
            stats['by_source'][source]['searched'] += 1

        for meta in successful_metadata:
            source = meta.source
            stats['by_source'][source]['downloaded'] += 1

        if progress_callback:
            progress_callback(f"\n✓ Complete: {stats['downloaded']}/{stats['searched']} images downloaded")
            for source, source_stats in stats['by_source'].items():
                progress_callback(
                    f"  {source}: {source_stats['downloaded']}/{source_stats['searched']}"
                )

        return stats

    async def _search_all_sources(
        self,
        city: City,
        category: ImageCategory,
        keywords: List[str],
        limit: int,
        progress_callback=None
    ) -> List[ImageMetadata]:
        """
        Search all sources in parallel.

        Args:
            city: City object
            category: Image category
            keywords: Search keywords
            limit: Max results per source
            progress_callback: Optional callback

        Returns:
            Combined list of metadata from all sources
        """
        tasks = []

        for source_name, scraper in self.scrapers.items():
            if progress_callback:
                progress_callback(f"  Searching {source_name}...")

            task = scraper.search(city, category, keywords, limit)
            tasks.append((source_name, task))

        # Run all searches in parallel
        results = await asyncio.gather(
            *[task for _, task in tasks],
            return_exceptions=True
        )

        # Combine results
        all_metadata = []
        for (source_name, _), result in zip(tasks, results):
            if isinstance(result, Exception):
                if progress_callback:
                    progress_callback(f"  ✗ {source_name}: {result}")
            elif isinstance(result, list):
                all_metadata.extend(result)
                if progress_callback:
                    progress_callback(f"  ✓ {source_name}: {len(result)} images found")
            else:
                if progress_callback:
                    progress_callback(f"  ⚠ {source_name}: unexpected result")

        return all_metadata

    async def _download_and_validate(
        self,
        metadata_list: List[ImageMetadata],
        output_dir: Path,
        deduplicator: Deduplicator,
        progress_callback=None
    ) -> List[ImageMetadata]:
        """
        Download and validate images.

        Args:
            metadata_list: List of image metadata
            output_dir: Output directory
            deduplicator: Deduplicator instance
            progress_callback: Optional callback

        Returns:
            List of successfully downloaded metadata
        """
        successful = []

        for i, metadata in enumerate(metadata_list, 1):
            if progress_callback and i % 10 == 0:
                progress_callback(f"  Progress: {i}/{len(metadata_list)}")

            try:
                # Generate filename
                extension = 'jpg'  # Could be determined from URL
                filename = self.file_manager.generate_filename(metadata, extension)
                metadata.filename = filename
                output_path = output_dir / filename

                # Skip if already exists
                if output_path.exists():
                    # Check if it's valid and add to deduplicator
                    if self.validator.is_valid_image(output_path):
                        deduplicator.add_hash(output_path)
                        successful.append(metadata)
                    continue

                # Get scraper for this source
                scraper = self.scrapers.get(metadata.source)
                if not scraper:
                    continue

                # Download
                download_success = await scraper.download(metadata, output_path)
                if not download_success:
                    continue

                # Validate resolution
                if not self.validator.is_valid_image(output_path):
                    output_path.unlink()
                    continue

                # Check for duplicates
                if deduplicator.is_duplicate(output_path):
                    output_path.unlink()
                    continue

                # Add to deduplicator
                deduplicator.add_hash(output_path)

                # Update metadata with actual info
                info = self.validator.validate_and_get_info(output_path)
                if info:
                    metadata.resolution = (info['width'], info['height'])
                    metadata.file_size_bytes = info['file_size_bytes']

                successful.append(metadata)

            except Exception as e:
                # Skip on error
                if progress_callback:
                    progress_callback(f"  ✗ Error downloading {metadata.url}: {e}")
                continue

        return successful

    def get_statistics(self) -> Dict:
        """Get download statistics."""
        return self.stats.copy()

    def reset_statistics(self):
        """Reset statistics."""
        self.stats = {
            'total_searched': 0,
            'total_downloaded': 0,
            'total_validated': 0,
            'total_duplicates': 0,
            'total_failed': 0,
            'by_source': {}
        }
