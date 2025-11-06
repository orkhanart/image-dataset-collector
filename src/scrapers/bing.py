"""Bing Image Search API scraper (supports SearchAPI.io and Microsoft Bing API)."""

import os
from typing import List
from pathlib import Path
from datetime import datetime
from src.scrapers.base import BaseScraper
from src.models import City, ImageCategory, ImageMetadata


class BingScraper(BaseScraper):
    """
    Scraper for Bing Image Search.

    Supports:
    - SearchAPI.io (https://www.searchapi.io/) - proxy service
    - Microsoft Bing API v7 (direct)

    Best features:
    - Precise resolution filtering
    - License filtering (Public domain/CC)
    - Excellent for architecture photos
    """

    def __init__(self, config: dict):
        """
        Initialize Bing scraper.

        Args:
            config: Bing source configuration
        """
        super().__init__(config, 'bing')

        self.api_key = os.getenv(config.get('api_key_env', 'BING_API_KEY'))

        # Auto-detect API provider
        # SearchAPI.io keys typically start with certain prefixes or are longer
        self.use_searchapi = config.get('use_searchapi', True)  # Default to SearchAPI.io

        if self.use_searchapi:
            self.endpoint = "https://www.searchapi.io/api/v1/search"
        else:
            self.endpoint = "https://api.bing.microsoft.com/v7.0/images/search"

        # Resolution requirements
        self.min_width = config.get('min_width', 1920)
        self.min_height = config.get('min_height', 1080)

        # Filtering options
        self.size_filter = config.get('size_filter', 'large')  # SearchAPI: small, medium, large, extra_large
        self.image_type = config.get('image_type', 'Photo')

    def validate_api_key(self) -> bool:
        """
        Check if API key is valid.

        Returns:
            True if API key exists
        """
        return bool(self.api_key)

    async def search(
        self,
        city: City,
        category: ImageCategory,
        keywords: List[str],
        limit: int
    ) -> List[ImageMetadata]:
        """
        Search Bing for images matching criteria.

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

        if not self.api_key:
            raise ValueError("Bing API key not found in environment")

        # Build search query
        query = self.build_search_query(city, keywords, use_local_terms=True)

        results = []
        offset = 0
        batch_size = min(50, self.config.get('batch_size', 50))  # Bing max is 150

        while len(results) < limit:
            # Prepare request parameters based on provider
            if self.use_searchapi:
                # SearchAPI.io format
                params = {
                    'engine': 'bing_images',
                    'q': query,
                    'api_key': self.api_key,
                    'num': min(batch_size, limit - len(results)),
                    'first': offset + 1,  # SearchAPI uses 1-based indexing
                    'size': self.size_filter,  # small, medium, large, extra_large
                    'min_size': f"{self.min_width}x{self.min_height}",
                }
                headers = {}
            else:
                # Microsoft Bing API v7 format
                params = {
                    'q': query,
                    'count': min(batch_size, limit - len(results)),
                    'offset': offset,
                    'minWidth': self.min_width,
                    'minHeight': self.min_height,
                    'size': self.size_filter,
                    'imageType': self.image_type,
                    'license': 'Public',
                    'safeSearch': 'Moderate'
                }
                headers = {
                    'Ocp-Apim-Subscription-Key': self.api_key
                }

            try:
                # Rate limit
                await self.rate_limiter.acquire()

                # Make request
                async with self.session.get(
                    self.endpoint,
                    params=params,
                    headers=headers
                ) as response:

                    if response.status == 200:
                        data = await response.json()

                        # Parse results (different format for SearchAPI vs Microsoft API)
                        if self.use_searchapi:
                            images = data.get('images', [])
                            # Also check if there's an error in the response
                            if 'error' in data:
                                break
                        else:
                            images = data.get('value', [])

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

                            except Exception as e:
                                # Skip invalid results
                                continue

                        offset += len(images)

                    elif response.status == 401:
                        raise ValueError("Invalid Bing API key")

                    elif response.status == 403:
                        raise ValueError("Bing API access forbidden (check subscription)")

                    elif response.status == 429:
                        # Rate limited
                        break

                    else:
                        # Other error
                        break

            except Exception as e:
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
        Parse Bing API image result into ImageMetadata.

        Supports both SearchAPI.io and Microsoft Bing API formats.

        Args:
            img: Image result from API
            city: City object
            category: Image category

        Returns:
            ImageMetadata or None if invalid
        """
        try:
            # Extract fields (handle both API formats)
            if self.use_searchapi:
                # SearchAPI.io format
                # original is a dict: {"link": "url", "width": "1920", "height": "1080"}
                original_obj = img.get('original', {})
                content_url = original_obj.get('link') if isinstance(original_obj, dict) else None
                name = img.get('title', '')

                # source is a dict: {"name": "site.com", "link": "url"}
                source_obj = img.get('source', {})
                host_page_url = source_obj.get('link', '') if isinstance(source_obj, dict) else ''

                # Get dimensions from original object
                if isinstance(original_obj, dict):
                    width = int(original_obj.get('width', 0))
                    height = int(original_obj.get('height', 0))
                else:
                    # Fallback: parse from tag (e.g., "1920 x 1080")
                    size_str = img.get('tag', '')
                    width, height = self._parse_dimensions(size_str)

            else:
                # Microsoft Bing API format
                content_url = img.get('contentUrl')
                name = img.get('name', '')
                host_page_url = img.get('hostPageUrl', '')
                width = img.get('width', 0)
                height = img.get('height', 0)

            if not content_url:
                return None

            # If dimensions not available, try to get from thumbnail
            if width == 0 or height == 0:
                # Skip images without dimension info
                return None

            # Verify resolution meets requirements
            if width < self.min_width or height < self.min_height:
                return None

            # Generate image ID
            position = img.get('position')
            image_id_raw = img.get('imageId') or position or content_url
            image_id = str(image_id_raw) if image_id_raw else self._extract_id_from_url(content_url)

            # Create metadata
            try:
                metadata = ImageMetadata(
                    source=self.source_name,
                    city=city.name,
                    category=category,
                    url=content_url,
                    filename='',  # Will be generated later
                    download_date=datetime.now(),
                    license='Public',  # Bing filtered by Public license
                    author=None,  # Bing doesn't provide author info
                    resolution=(width, height),
                    file_size_bytes=img.get('contentSize'),
                    perceptual_hash=None,  # Will be computed after download
                    original_id=image_id
                )
                return metadata
            except Exception as validation_error:
                # Validation failed - skip this image
                return None

        except Exception as e:
            return None

    def _parse_dimensions(self, size_str: str) -> tuple[int, int]:
        """
        Parse dimensions from size string.

        SearchAPI.io returns dimensions as "1920 x 1080" format.

        Args:
            size_str: Size string (e.g., "1920 x 1080")

        Returns:
            (width, height) tuple or (0, 0) if parsing fails
        """
        try:
            if not size_str:
                return (0, 0)

            # Handle format: "1920 x 1080" or "1920x1080"
            parts = size_str.replace(' ', '').lower().split('x')
            if len(parts) == 2:
                width = int(parts[0])
                height = int(parts[1])
                return (width, height)

        except Exception:
            pass

        return (0, 0)

    def _sanitize_url_component(self, component: str) -> str:
        """
        Sanitize URL component for safe use in filename.

        Args:
            component: URL component to sanitize

        Returns:
            Sanitized string safe for filenames
        """
        # Remove path separators (critical for security)
        component = component.replace('/', '_').replace('\\', '_')
        component = component.replace('..', '_')

        # Only allow alphanumeric, dash, underscore, dot
        sanitized = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in component)

        # Strip dangerous leading/trailing characters
        sanitized = sanitized.strip('._')

        return sanitized or 'unknown'

    def _extract_id_from_url(self, url: str) -> str:
        """
        Extract a safe unique ID from image URL.

        Args:
            url: Image URL

        Returns:
            Sanitized unique identifier safe for filenames
        """
        # Use last part of URL path as ID
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            path_parts = parsed.path.split('/')
            if path_parts:
                filename = path_parts[-1].split('?')[0][:50]
                # CRITICAL: Sanitize to prevent path traversal
                return self._sanitize_url_component(filename)
        except Exception:
            pass

        # Fallback: use stable hash (SHA256 instead of Python hash())
        import hashlib
        url_hash = hashlib.sha256(url.encode('utf-8')).hexdigest()
        return url_hash[:12]

    async def download(
        self,
        metadata: ImageMetadata,
        output_path: Path
    ) -> bool:
        """
        Download image from Bing URL.

        Args:
            metadata: Image metadata with URL
            output_path: Path to save image

        Returns:
            True if successful, False otherwise
        """
        try:
            return await self.download_with_retry(
                str(metadata.url),
                output_path,
                max_retries=3
            )
        except Exception as e:
            return False

    async def get_total_results(
        self,
        city: City,
        category: ImageCategory,
        keywords: List[str]
    ) -> int:
        """
        Get estimated total results for a query.

        Args:
            city: City object
            category: Image category
            keywords: Search keywords

        Returns:
            Estimated total results
        """
        if not self.session:
            raise RuntimeError("Session not initialized")

        query = self.build_search_query(city, keywords, use_local_terms=True)

        params = {
            'q': query,
            'count': 1,
            'minWidth': self.min_width,
            'minHeight': self.min_height,
            'size': self.size_filter,
            'imageType': self.image_type,
            'license': 'Public'
        }

        headers = {
            'Ocp-Apim-Subscription-Key': self.api_key
        }

        try:
            await self.rate_limiter.acquire()

            async with self.session.get(
                self.endpoint,
                params=params,
                headers=headers
            ) as response:

                if response.status == 200:
                    data = await response.json()
                    return data.get('totalEstimatedMatches', 0)

        except Exception:
            pass

        return 0
