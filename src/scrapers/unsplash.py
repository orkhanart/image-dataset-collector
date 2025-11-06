"""Unsplash API scraper."""

import os
from typing import List
from pathlib import Path
from datetime import datetime
from src.scrapers.base import BaseScraper
from src.models import City, ImageCategory, ImageMetadata


class UnsplashScraper(BaseScraper):
    """
    Scraper for Unsplash API.

    Features:
    - Typically 4K+ resolution by default
    - Free license (no attribution required for training)
    - High-quality professional photos
    - Rate limit: 50 requests/hour (free tier)
    """

    def __init__(self, config: dict):
        """
        Initialize Unsplash scraper.

        Args:
            config: Unsplash source configuration
        """
        super().__init__(config, 'unsplash')

        self.access_key = os.getenv(config.get('api_key_env', 'UNSPLASH_ACCESS_KEY'))
        self.api_base = "https://api.unsplash.com"

        # Resolution requirements (Unsplash typically exceeds these easily)
        self.min_width = config.get('min_width', 1920)
        self.min_height = config.get('min_height', 1080)

        # Download size ('full' for maximum resolution)
        self.download_size = config.get('download_size', 'full')

    def validate_api_key(self) -> bool:
        """
        Check if API key is valid.

        Returns:
            True if API key exists
        """
        return bool(self.access_key)

    async def search(
        self,
        city: City,
        category: ImageCategory,
        keywords: List[str],
        limit: int
    ) -> List[ImageMetadata]:
        """
        Search Unsplash for images matching criteria.

        Args:
            city: City object
            category: Image category
            keywords: Search keywords
            limit: Maximum number of results

        Returns:
            List of ImageMetadata objects
        """
        if not self.session:
            raise RuntimeError("Session not initialized. Use 'async with scraper:'")

        if not self.access_key:
            raise ValueError("Unsplash access key not found in environment")

        # Build search query
        query = self.build_search_query(city, keywords, use_local_terms=False)

        results = []
        page = 1
        per_page = min(30, self.config.get('batch_size', 30))  # Unsplash max is 30

        while len(results) < limit:
            # Prepare request
            url = f"{self.api_base}/search/photos"

            params = {
                'query': query,
                'page': page,
                'per_page': min(per_page, limit - len(results)),
                'orientation': 'landscape'  # Prefer landscape for architecture
            }

            headers = {
                'Authorization': f'Client-ID {self.access_key}',
                'Accept-Version': 'v1'
            }

            try:
                # Rate limit
                await self.rate_limiter.acquire()

                # Make request
                async with self.session.get(
                    url,
                    params=params,
                    headers=headers
                ) as response:

                    if response.status == 200:
                        data = await response.json()

                        # Parse results
                        images = data.get('results', [])

                        if not images:
                            # No more results
                            break

                        for img in images:
                            try:
                                metadata = self._parse_image_result(img, city, category)
                                if metadata:
                                    results.append(metadata)

                                    if len(results) >= limit:
                                        break

                            except Exception:
                                # Skip invalid results
                                continue

                        page += 1

                    elif response.status == 401:
                        raise ValueError("Invalid Unsplash access key")

                    elif response.status == 403:
                        raise ValueError("Unsplash API access forbidden (check rate limit)")

                    elif response.status == 429:
                        # Rate limited
                        break

                    else:
                        # Other error
                        break

            except Exception:
                # Stop on error
                break

        return results

    def _parse_image_result(
        self,
        img: dict,
        city: City,
        category: ImageCategory
    ) -> ImageMetadata | None:
        """
        Parse Unsplash API image result into ImageMetadata.

        Args:
            img: Image result from API
            city: City object
            category: Image category

        Returns:
            ImageMetadata or None if invalid
        """
        try:
            # Get URLs object
            urls = img.get('urls', {})

            # Download URL (full resolution)
            download_url = urls.get(self.download_size) or urls.get('full') or urls.get('raw')
            if not download_url:
                return None

            # Get dimensions
            width = img.get('width', 0)
            height = img.get('height', 0)

            # Verify resolution meets requirements
            # Note: Unsplash typically 4K+, so this should pass easily
            if width < self.min_width or height < self.min_height:
                return None

            # Extract metadata
            image_id = img.get('id', '')
            description = img.get('description') or img.get('alt_description', '')
            author = img.get('user', {}).get('name', '')

            # Create metadata
            metadata = ImageMetadata(
                source=self.source_name,
                city=city.name,
                category=category,
                url=download_url,
                filename='',  # Will be generated later
                download_date=datetime.now(),
                license='Unsplash License (free)',
                author=author,
                resolution=(width, height),
                file_size_bytes=None,  # Not provided by API
                perceptual_hash=None,  # Will be computed after download
                original_id=image_id
            )

            return metadata

        except Exception:
            return None

    async def download(
        self,
        metadata: ImageMetadata,
        output_path: Path
    ) -> bool:
        """
        Download image from Unsplash URL.

        Args:
            metadata: Image metadata with URL
            output_path: Path to save image

        Returns:
            True if successful, False otherwise
        """
        try:
            # Trigger download tracking (required by Unsplash API)
            if metadata.original_id:
                await self._trigger_download_tracking(metadata.original_id)

            # Download image
            return await self.download_with_retry(
                str(metadata.url),
                output_path,
                max_retries=3
            )
        except Exception:
            return False

    async def _trigger_download_tracking(self, photo_id: str):
        """
        Trigger download tracking endpoint (required by Unsplash API).

        Args:
            photo_id: Unsplash photo ID
        """
        if not self.session or not self.access_key:
            return

        url = f"{self.api_base}/photos/{photo_id}/download"
        headers = {
            'Authorization': f'Client-ID {self.access_key}'
        }

        try:
            await self.rate_limiter.acquire()
            async with self.session.get(url, headers=headers) as response:
                # Just trigger the endpoint, don't need the response
                pass
        except Exception:
            # Non-critical, just log for stats
            pass
