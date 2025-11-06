"""Base scraper architecture for all image sources."""

from abc import ABC, abstractmethod
from typing import List
from pathlib import Path
import aiohttp
import asyncio
from src.models import City, ImageCategory, ImageMetadata
from src.utils.rate_limiter import RateLimiter


class BaseScraper(ABC):
    """
    Abstract base class for image scrapers.

    All scrapers must implement search() and download() methods.
    """

    def __init__(self, config: dict, source_name: str):
        """
        Initialize scraper.

        Args:
            config: Source configuration dictionary
            source_name: Name of the source (e.g., 'bing', 'unsplash')
        """
        self.config = config
        self.source_name = source_name
        self.rate_limiter = RateLimiter(config.get('rate_limit', 1000))
        self.session: aiohttp.ClientSession | None = None
        self.timeout = aiohttp.ClientTimeout(total=60)

    @abstractmethod
    async def search(
        self,
        city: City,
        category: ImageCategory,
        keywords: List[str],
        limit: int
    ) -> List[ImageMetadata]:
        """
        Search for images matching criteria.

        Returns metadata only, no downloading yet.

        Args:
            city: City object
            category: Image category
            keywords: List of search keywords
            limit: Maximum number of results

        Returns:
            List of ImageMetadata objects
        """
        pass

    @abstractmethod
    async def download(
        self,
        metadata: ImageMetadata,
        output_path: Path
    ) -> bool:
        """
        Download single image to output_path.

        Args:
            metadata: Image metadata with URL
            output_path: Path to save image

        Returns:
            True if successful, False otherwise
        """
        pass

    @abstractmethod
    def validate_api_key(self) -> bool:
        """
        Check if API key is valid.

        Returns:
            True if valid, False otherwise
        """
        pass

    async def __aenter__(self):
        """Context manager entry - create aiohttp session."""
        self.session = aiohttp.ClientSession(timeout=self.timeout)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - close aiohttp session."""
        if self.session:
            try:
                await self.session.close()
            except Exception:
                # Log but don't raise to avoid masking original exception
                pass
            finally:
                self.session = None
        return False  # Don't suppress exceptions

    async def download_with_retry(
        self,
        url: str,
        output_path: Path,
        max_retries: int = 3
    ) -> bool:
        """
        Download file with retry logic.

        Args:
            url: URL to download
            output_path: Path to save file
            max_retries: Maximum retry attempts

        Returns:
            True if successful, False otherwise
        """
        if not self.session:
            raise RuntimeError("Session not initialized. Use async with scraper:")

        for attempt in range(max_retries):
            try:
                await self.rate_limiter.acquire()

                async with self.session.get(url) as response:
                    if response.status == 200:
                        content = await response.read()

                        # Use atomic write with temporary file
                        temp_path = output_path.with_suffix('.tmp')
                        try:
                            # Write to temporary file first
                            with open(temp_path, 'wb') as f:
                                f.write(content)

                            # Atomic move to final location
                            temp_path.replace(output_path)
                            return True

                        except Exception as e:
                            # Clean up temp file on error
                            if temp_path.exists():
                                try:
                                    temp_path.unlink()
                                except Exception:
                                    pass
                            raise

                    elif response.status == 429:
                        # Rate limited - wait longer
                        wait_time = 2 ** attempt  # Exponential backoff
                        await asyncio.sleep(wait_time)

                    else:
                        # Other error
                        if attempt == max_retries - 1:
                            return False

            except asyncio.TimeoutError:
                if attempt == max_retries - 1:
                    return False
                await asyncio.sleep(1)

            except Exception as e:
                if attempt == max_retries - 1:
                    return False
                await asyncio.sleep(1)

        return False

    def build_search_query(
        self,
        city: City,
        keywords: List[str],
        use_local_terms: bool = True
    ) -> str:
        """
        Build search query from city and keywords.

        Args:
            city: City object
            keywords: List of keywords
            use_local_terms: Include local language terms

        Returns:
            Search query string
        """
        terms = []

        # Add city names (English)
        terms.extend(city.search_terms.get('en', [city.name]))

        # Add local language terms if requested
        if use_local_terms and 'local' in city.search_terms:
            terms.extend(city.search_terms['local'])

        # Add keywords
        terms.extend(keywords)

        return ' '.join(terms)

    async def test_connection(self) -> bool:
        """
        Test API connection.

        Returns:
            True if connection successful
        """
        try:
            return self.validate_api_key()
        except Exception:
            return False
