# Image Dataset Collector - Implementation Plan

**Project Goal:** Build a multi-source image dataset collector for training GANs and LoRA models for 8 cities

**Cities:** Tbilisi, Baku, Tashkent, Almaty, Erevan, Salalah, Kabul, Damascus

**Target:** 1000s of HIGH-RESOLUTION images per city across 4 categories (old architecture, new architecture, sketches, satellite)

**Image Quality Requirements:**
- **Minimum resolution:** 1920x1080 (Full HD) OR both dimensions ≥1000px
- **Preferred:** Higher resolutions (2K, 4K) for better model training
- **Format:** JPG, PNG (lossless preferred for training data)

---

## Phase 0: Research & Validation ⚠️ CRITICAL - No coding yet

**Goal:** Verify what actually works before writing any code

### 0.1 API Research & Testing

- [ ] **Flickr API**
  - Check current API status and rate limits
  - Verify geolocation search works for all 8 cities
  - Test license filtering options
  - **CRITICAL:** Confirm high-resolution image availability (Original/Large sizes)
  - Test size filtering: minimum 1920x1080 or 1000x1000
  - Document: Rate limits, authentication requirements, available sizes

- [ ] **Bing Image Search API**
  - Verify free tier exists and limits
  - Test search quality for architecture queries
  - Check if it requires Azure account
  - **CRITICAL:** Test size filter for high-res images (Large, Wallpaper sizes)
  - Verify minimum resolution filtering capability
  - Document: Costs, rate limits, search quality, available resolutions

- [ ] **Unsplash API**
  - Check if location-based search exists
  - Verify rate limits (50 requests/hour on free tier?)
  - Test search relevance for your cities
  - **ADVANTAGE:** Unsplash typically has high-res images by default
  - Test download of "full" resolution images
  - Document: Rate limits, search capabilities, typical resolutions

- [ ] **Satellite Imagery**
  - Research Sentinel Hub API (free tier limits?)
  - Check USGS Earth Explorer programmatic access
  - Verify resolution available for your cities
  - Test if coordinates are sufficient or need boundary polygons
  - Document: Resolution, coverage, access method

- [ ] **Gallery-dl**
  - Test if Instagram scraping still works (they change this frequently)
  - Check Pinterest API vs scraping
  - Document: Reliability, legal concerns

**Deliverable:** `research_findings.md` with API status, rate limits, authentication requirements, and feasibility scores

### 0.2 Legal/Licensing Research

- [ ] Document licensing terms for each source
- [ ] Create attribution requirements document
- [ ] Determine if dataset can be used for commercial AI training
- [ ] Research GDPR/privacy concerns for public photos

**Deliverable:** `licensing.md`

### 0.3 Test Queries

- [ ] Manually test search queries on each platform:
  - "Tbilisi architecture"
  - "Tbilisi old town"
  - "Tbilisi modern buildings"
  - "თბილისი არქიტექტურა" (Georgian script - might improve results)
  - Same for other cities with local scripts

- [ ] Document which queries yield best results per city
- [ ] Estimate realistic image counts per source
- [ ] Test date filtering for old vs new architecture
- [ ] Test sketch/drawing search quality

**Deliverable:** `search_queries.md` with best queries and estimated yields

---

## Phase 1: Project Foundation

### 1.1 Directory Structure

```
image-dataset-collector/
├── .env.example              # API key template
├── .gitignore
├── requirements.txt
├── README.md
├── IMPLEMENTATION_PLAN.md    # This file
├── docs/
│   ├── research_findings.md
│   ├── licensing.md
│   └── search_queries.md
├── config/
│   ├── cities.yaml
│   ├── sources.yaml
│   └── search_terms.yaml
├── src/
│   ├── __init__.py
│   ├── config_loader.py     # Load and validate YAML configs
│   ├── models.py            # Data classes (City, ImageMetadata, etc.)
│   ├── scrapers/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── flickr.py
│   │   ├── bing.py
│   │   ├── unsplash.py
│   │   └── satellite.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── image_validator.py
│   │   ├── deduplicator.py
│   │   ├── file_manager.py
│   │   └── rate_limiter.py
│   ├── download_manager.py
│   └── cli.py
├── tests/
│   ├── __init__.py
│   ├── test_config_loader.py
│   ├── test_scrapers.py
│   └── test_utils.py
└── datasets/                # Output directory (gitignored)
    ├── Tbilisi/
    │   ├── architecture_old/
    │   ├── architecture_new/
    │   ├── sketches/
    │   └── satellite/
    └── ...
```

- [ ] Create directory structure
- [ ] Initialize git repository
- [ ] Create `.gitignore` (exclude datasets/, .env, __pycache__)
- [ ] Create `requirements.txt` (initial dependencies)

### 1.2 Configuration Schema Design

**cities.yaml**
```yaml
cities:
  - name: Tbilisi
    country: Georgia
    coordinates:
      lat: 41.7151
      lon: 44.8271
    search_terms:
      en: ["Tbilisi", "Tiflis"]
      local: ["თბილისი"]
    bounding_box:  # For satellite imagery
      min_lat: 41.6
      max_lat: 41.8
      min_lon: 44.7
      max_lon: 44.9

  - name: Baku
    country: Azerbaijan
    coordinates:
      lat: 40.4093
      lon: 49.8671
    search_terms:
      en: ["Baku"]
      local: ["Bakı"]
    bounding_box:
      min_lat: 40.3
      max_lat: 40.5
      min_lon: 49.7
      max_lon: 50.0

  # ... remaining cities
```

**sources.yaml**
```yaml
sources:
  flickr:
    enabled: true
    api_key_env: FLICKR_API_KEY
    api_secret_env: FLICKR_API_SECRET
    rate_limit: 3600  # requests per hour
    batch_size: 100
    min_resolution: 1920  # Minimum 1920px on shortest side
    min_width: 1920       # For Full HD minimum
    min_height: 1080      # For Full HD minimum
    preferred_sizes:      # Download priority
      - "Original"        # Best quality
      - "Large 2048"      # 2K
      - "Large 1600"      # HD+
    licenses:  # Only CC and public domain
      - "cc-by"
      - "cc-by-sa"
      - "cc0"
      - "public-domain"

  bing:
    enabled: true
    api_key_env: BING_API_KEY
    rate_limit: 1000  # requests per month (free tier)
    batch_size: 50
    min_resolution: 1920  # Minimum 1920px on shortest side
    min_width: 1920
    min_height: 1080
    size_filter: "Large"  # Bing size filter: Large, Wallpaper

  unsplash:
    enabled: true
    api_key_env: UNSPLASH_ACCESS_KEY
    rate_limit: 50  # requests per hour
    batch_size: 30
    min_resolution: 1920  # Minimum 1920px on shortest side
    min_width: 1920
    min_height: 1080
    download_size: "full" # Unsplash provides full, regular, small
    # Unsplash typically 4K+ so should meet requirements easily

  satellite:
    enabled: true
    provider: "sentinel"  # or "usgs" or "mapbox"
    api_key_env: SENTINEL_API_KEY
    zoom_levels: [16, 17, 18]  # Higher zoom for better resolution
    tile_format: "png"
    tile_size: 512  # Higher res tiles
    min_resolution: 2048  # Satellite imagery benefits from higher res
```

**search_terms.yaml**
```yaml
categories:
  architecture_old:
    keywords:
      - "old architecture"
      - "historical buildings"
      - "soviet architecture"
      - "old town"
      - "heritage"
    exclude:
      - "new"
      - "modern"
      - "contemporary"
    time_range: "before:2000"  # If API supports

  architecture_new:
    keywords:
      - "modern architecture"
      - "contemporary buildings"
      - "new development"
      - "skyscraper"
    time_range: "after:2000"

  sketches:
    keywords:
      - "sketch"
      - "drawing"
      - "illustration"
      - "architectural drawing"
      - "pencil sketch"

  satellite:
    description: "Satellite and aerial imagery"
    # No keywords, uses coordinates
```

- [ ] Create YAML configuration files
- [ ] Add all 8 cities with correct coordinates
- [ ] Research and add bounding boxes for satellite imagery
- [ ] Add local language search terms for each city

### 1.3 Data Models (using Pydantic)

**File:** `src/models.py`

```python
from pydantic import BaseModel, HttpUrl, Field
from datetime import datetime
from enum import Enum
from pathlib import Path

class ImageCategory(str, Enum):
    ARCHITECTURE_OLD = "architecture_old"
    ARCHITECTURE_NEW = "architecture_new"
    SKETCH = "sketches"
    SATELLITE = "satellite"

class Coordinates(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)

class BoundingBox(BaseModel):
    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float

class City(BaseModel):
    name: str
    country: str
    coordinates: Coordinates
    search_terms: dict[str, list[str]]
    bounding_box: BoundingBox | None = None

class ImageMetadata(BaseModel):
    source: str
    city: str
    category: ImageCategory
    url: HttpUrl
    filename: str
    download_date: datetime
    license: str | None = None
    author: str | None = None
    resolution: tuple[int, int] | None = None
    file_size_bytes: int | None = None
    perceptual_hash: str | None = None
    original_id: str | None = None  # Source-specific ID

class DownloadState(BaseModel):
    """For resume capability"""
    city: str
    category: str
    source: str
    completed_ids: set[str]
    last_updated: datetime
```

- [ ] Implement data models with Pydantic
- [ ] Add validation for all fields
- [ ] Add tests for model validation

---

## Phase 2: Core Components (Build Bottom-Up)

### 2.1 Configuration Loader

**File:** `src/config_loader.py`

```python
import yaml
from pathlib import Path
from typing import List, Dict
from src.models import City
import os

class ConfigLoader:
    def __init__(self, config_dir: Path):
        self.config_dir = config_dir

    def load_cities(self) -> List[City]:
        """Load and validate cities.yaml"""
        # 1. Read YAML
        # 2. Validate against Pydantic model
        # 3. Handle errors gracefully
        pass

    def load_sources(self) -> Dict:
        """Load sources.yaml and check env vars"""
        # 1. Read YAML
        # 2. Check if required env vars exist
        # 3. Warn about missing API keys
        pass

    def load_search_terms(self) -> Dict:
        """Load search_terms.yaml"""
        pass

    def validate_env_vars(self, sources: Dict) -> Dict[str, bool]:
        """Check which API keys are available"""
        pass
```

- [ ] Implement ConfigLoader class
- [ ] Add error handling for missing files
- [ ] Add validation for YAML structure
- [ ] Test with valid/invalid YAML
- [ ] Test with missing environment variables

**Tests:**
- [ ] Test loading valid cities.yaml
- [ ] Test with invalid coordinates
- [ ] Test with missing required fields
- [ ] Test environment variable validation

### 2.2 Rate Limiter

**File:** `src/utils/rate_limiter.py`

```python
import time
from collections import deque
import asyncio

class RateLimiter:
    """Token bucket rate limiter"""
    def __init__(self, requests_per_hour: int):
        self.rate = requests_per_hour / 3600  # requests per second
        self.requests = deque()

    async def acquire(self):
        """Wait if necessary to respect rate limit"""
        # Implement token bucket algorithm
        pass
```

- [ ] Implement rate limiter
- [ ] Test with various rate limits
- [ ] Test concurrent requests

### 2.3 Base Scraper Architecture

**File:** `src/scrapers/base.py`

```python
from abc import ABC, abstractmethod
from typing import List
from pathlib import Path
from src.models import City, ImageCategory, ImageMetadata
from src.utils.rate_limiter import RateLimiter
import aiohttp

class BaseScraper(ABC):
    def __init__(self, config: dict):
        self.config = config
        self.rate_limiter = RateLimiter(config.get('rate_limit', 1000))
        self.session: aiohttp.ClientSession | None = None

    @abstractmethod
    async def search(
        self,
        city: City,
        category: ImageCategory,
        limit: int
    ) -> List[ImageMetadata]:
        """
        Search for images matching criteria.
        Returns metadata only, no downloading yet.
        """
        pass

    @abstractmethod
    async def download(
        self,
        metadata: ImageMetadata,
        output_path: Path
    ) -> bool:
        """Download single image to output_path"""
        pass

    @abstractmethod
    def validate_api_key(self) -> bool:
        """Check if API key is valid"""
        pass

    async def __aenter__(self):
        """Context manager for async session"""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
```

- [ ] Implement BaseScraper abstract class
- [ ] Add context manager support for sessions
- [ ] Add retry logic decorator
- [ ] Add timeout handling

### 2.4 Image Utilities

**File:** `src/utils/image_validator.py`
```python
from pathlib import Path
from PIL import Image
from typing import Tuple, Optional

class ImageValidator:
    def __init__(
        self,
        min_width: int = 1920,
        min_height: int = 1080,
        min_either_dimension: int = 1000  # Alternative: either side >= 1000px
    ):
        self.min_width = min_width
        self.min_height = min_height
        self.min_either_dimension = min_either_dimension

    def is_valid_image(self, file_path: Path) -> bool:
        """
        Check if file is valid image and meets resolution requirements.

        Valid if:
        - Full HD: width >= 1920 AND height >= 1080 (landscape/portrait)
        - OR both dimensions >= 1000px
        """
        try:
            with Image.open(file_path) as img:
                width, height = img.size

                # Option 1: Full HD minimum (either orientation)
                is_full_hd = (
                    (width >= self.min_width and height >= self.min_height) or
                    (width >= self.min_height and height >= self.min_width)
                )

                # Option 2: Both dimensions >= 1000px
                is_large_square = (
                    width >= self.min_either_dimension and
                    height >= self.min_either_dimension
                )

                return is_full_hd or is_large_square
        except Exception:
            return False

    def get_resolution(self, file_path: Path) -> Optional[Tuple[int, int]]:
        """Get image resolution"""
        try:
            with Image.open(file_path) as img:
                return img.size
        except Exception:
            return None

    def get_file_size(self, file_path: Path) -> int:
        """Get file size in bytes"""
        return file_path.stat().st_size

    def get_megapixels(self, file_path: Path) -> Optional[float]:
        """Calculate megapixels for quality assessment"""
        resolution = self.get_resolution(file_path)
        if resolution:
            width, height = resolution
            return (width * height) / 1_000_000
        return None
```

**File:** `src/utils/deduplicator.py`
```python
import imagehash
from PIL import Image
from pathlib import Path
from typing import Set

class Deduplicator:
    def __init__(self, hash_size: int = 8, threshold: int = 5):
        self.hash_size = hash_size
        self.threshold = threshold
        self.seen_hashes: Set[str] = set()

    def compute_hash(self, image_path: Path) -> str:
        """Compute perceptual hash (pHash)"""
        img = Image.open(image_path)
        return str(imagehash.phash(img, hash_size=self.hash_size))

    def is_duplicate(self, image_path: Path) -> bool:
        """Check if image is duplicate of any seen image"""
        img_hash = self.compute_hash(image_path)

        # Check Hamming distance with all seen hashes
        for seen_hash in self.seen_hashes:
            distance = imagehash.hex_to_hash(img_hash) - imagehash.hex_to_hash(seen_hash)
            if distance <= self.threshold:
                return True

        return False

    def add_hash(self, image_path: Path):
        """Add image hash to seen set"""
        img_hash = self.compute_hash(image_path)
        self.seen_hashes.add(img_hash)

    def save_state(self, file_path: Path):
        """Save seen hashes to file for resume capability"""
        pass

    def load_state(self, file_path: Path):
        """Load seen hashes from file"""
        pass
```

**File:** `src/utils/file_manager.py`
```python
from pathlib import Path
from src.models import City, ImageCategory

class FileManager:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir

    def get_output_dir(self, city: City, category: ImageCategory) -> Path:
        """Get output directory for city/category"""
        output_dir = self.base_dir / city.name / category.value
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    def get_metadata_file(self, city: City, category: ImageCategory) -> Path:
        """Get path to metadata CSV file"""
        return self.get_output_dir(city, category) / "metadata.csv"

    def generate_filename(self, metadata: ImageMetadata, extension: str) -> str:
        """Generate unique filename"""
        # source_originalid_timestamp.ext
        pass
```

- [ ] Implement ImageValidator
- [ ] Implement Deduplicator with perceptual hashing
- [ ] Implement FileManager
- [ ] Test with various image formats
- [ ] Test deduplication with similar images

**Tests:**
- [ ] Test validator with corrupt images
- [ ] Test validator with various resolutions
- [ ] Test deduplicator with duplicate images
- [ ] Test deduplicator with similar but different images

---

## Phase 3: Implement Scrapers One-by-One

### 3.1 Flickr Scraper (Start Here - Most Reliable)

**File:** `src/scrapers/flickr.py`

```python
import flickrapi
from src.scrapers.base import BaseScraper
from src.models import City, ImageCategory, ImageMetadata
from typing import List
import os

class FlickrScraper(BaseScraper):
    def __init__(self, config: dict):
        super().__init__(config)
        api_key = os.getenv(config['api_key_env'])
        api_secret = os.getenv(config['api_secret_env'])
        self.flickr = flickrapi.FlickrAPI(api_key, api_secret, format='parsed-json')

    def validate_api_key(self) -> bool:
        """Test API connection"""
        try:
            self.flickr.test.echo()
            return True
        except Exception:
            return False

    async def search(
        self,
        city: City,
        category: ImageCategory,
        limit: int
    ) -> List[ImageMetadata]:
        """
        Search Flickr using:
        1. Location-based search (lat/lon + radius)
        2. Text search with city name + category keywords
        3. Filter by license
        4. **CRITICAL:** Filter by minimum size - use 'Large' or 'Original' only
        5. Request 'url_o' (original) or 'url_k/h' (large sizes)
        """
        # Implementation notes:
        # - Use extras='url_o,url_k,url_h' to get high-res URLs
        # - Filter: min_taken_date for old/new architecture
        # - Only accept photos with original/large sizes available
        pass

    async def download(self, metadata: ImageMetadata, output_path: Path) -> bool:
        """Download image from Flickr URL"""
        # Use aiohttp to download
        pass
```

- [ ] Implement FlickrScraper
- [ ] Add location-based search
- [ ] Add keyword search
- [ ] Add license filtering
- [ ] Add size filtering
- [ ] Implement download method

**Testing Strategy:**
- [ ] Test API key validation
- [ ] Test search with Tbilisi only
- [ ] Start with limit=10 images
- [ ] **CRITICAL:** Verify all returned images have high-res URLs (url_o, url_k, url_h)
- [ ] Test actual download and verify resolution >= 1920x1080 or 1000x1000
- [ ] Verify metadata includes resolution info
- [ ] Check rate limiting works
- [ ] Test download function
- [ ] Verify license filtering works

**Success Criteria:**
- Successfully download 50 HIGH-RESOLUTION architecture images for Tbilisi
- **100% of images meet 1920x1080 OR 1000x1000 minimum**
- No rate limit errors
- Metadata correctly recorded with resolution info
- Resolution distribution logged (how many 2K, 4K, etc.)

### 3.2 Bing Scraper

**File:** `src/scrapers/bing.py`

```python
from src.scrapers.base import BaseScraper
from src.models import City, ImageCategory, ImageMetadata
from typing import List
import os
import aiohttp

class BingScraper(BaseScraper):
    def __init__(self, config: dict):
        super().__init__(config)
        self.api_key = os.getenv(config['api_key_env'])
        self.endpoint = "https://api.bing.microsoft.com/v7.0/images/search"

    def validate_api_key(self) -> bool:
        """Test API connection"""
        # Make test request
        pass

    async def search(
        self,
        city: City,
        category: ImageCategory,
        limit: int
    ) -> List[ImageMetadata]:
        """
        Use Bing Image Search API v7
        Build query: "{city} {category keywords}"
        Filter by:
        - size: 'Large' or 'Wallpaper' (API parameter)
        - minWidth: 1920, minHeight: 1080
        - license, freshness
        """
        # Implementation notes:
        # - Use imageType parameter
        # - size parameter: 'Large' or 'Wallpaper'
        # - Parse contentUrl for actual high-res image
        pass

    def _build_query(self, city: City, category: ImageCategory) -> str:
        """Build search query from city and category"""
        pass
```

- [ ] Implement BingScraper
- [ ] Add query building logic
- [ ] Add filtering
- [ ] Test with multiple cities

### 3.3 Unsplash Scraper

**File:** `src/scrapers/unsplash.py`

```python
from src.scrapers.base import BaseScraper
from unsplash.api import Api as UnsplashApi
from unsplash.auth import Auth
import os

class UnsplashScraper(BaseScraper):
    def __init__(self, config: dict):
        super().__init__(config)
        access_key = os.getenv(config['api_key_env'])
        self.api = UnsplashApi(Auth(access_key))

    async def search(
        self,
        city: City,
        category: ImageCategory,
        limit: int
    ) -> List[ImageMetadata]:
        """
        Search Unsplash
        Note: May not have location-based search
        Rely on keyword search

        **ADVANTAGE:** Unsplash images are typically 4K+ resolution
        - Download 'full' or 'raw' size (not 'regular' or 'small')
        - Most images will easily meet 1920x1080 requirement
        """
        # Implementation notes:
        # - Use search.photos() endpoint
        # - Download from urls.full or urls.raw
        # - Unsplash requires attribution, store photographer info
        pass
```

- [ ] Implement UnsplashScraper
- [ ] Test search quality
- [ ] Handle rate limits (50/hour)

### 3.4 Satellite Scraper (Most Complex)

**File:** `src/scrapers/satellite.py`

```python
from src.scrapers.base import BaseScraper
from src.models import City, ImageCategory, ImageMetadata
from typing import List

class SatelliteScraper(BaseScraper):
    """
    Options:
    1. Sentinel Hub API (requires account)
    2. USGS Earth Explorer (free but complex)
    3. Map tile download (Google/Mapbox - legal gray area)

    Start with simplest: Tile-based download
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.provider = config.get('provider', 'sentinel')
        self.zoom_levels = config.get('zoom_levels', [14, 15])

    def _get_tile_coords(self, city: City, zoom: int) -> List[tuple]:
        """
        Convert lat/lon to tile coordinates
        For bounding box, get all tiles in range
        """
        pass

    async def search(
        self,
        city: City,
        category: ImageCategory,
        limit: int
    ) -> List[ImageMetadata]:
        """
        Calculate tiles needed for city bounding box
        Generate tile URLs
        """
        pass
```

- [ ] Research best satellite source (based on Phase 0)
- [ ] Implement tile coordinate calculation
- [ ] Implement download for chosen provider
- [ ] Test coverage for one city

---

## Phase 4: Orchestration & CLI

### 4.1 Download Manager

**File:** `src/download_manager.py`

```python
from pathlib import Path
from typing import List, Dict
import asyncio
from src.scrapers.base import BaseScraper
from src.models import City, ImageCategory, ImageMetadata
from src.utils.deduplicator import Deduplicator
from src.utils.image_validator import ImageValidator
from src.utils.file_manager import FileManager
import csv
from tqdm.asyncio import tqdm

class DownloadManager:
    def __init__(
        self,
        scrapers: Dict[str, BaseScraper],
        output_dir: Path,
        config: dict
    ):
        self.scrapers = scrapers
        self.file_manager = FileManager(output_dir)
        self.deduplicator = Deduplicator()
        self.validator = ImageValidator(
            min_width=config.get('min_width', 1920),
            min_height=config.get('min_height', 1080),
            min_either_dimension=config.get('min_either_dimension', 1000)
        )

    async def download_for_city(
        self,
        city: City,
        categories: List[ImageCategory],
        limit_per_source: int
    ):
        """
        1. Run all enabled scrapers in parallel
        2. Collect metadata
        3. Download images
        4. Validate and deduplicate
        5. Save to organized folders
        6. Log metadata to CSV
        """
        for category in categories:
            print(f"\nProcessing {city.name} - {category.value}")

            # Search phase
            all_metadata = await self._search_all_sources(
                city, category, limit_per_source
            )

            # Download phase
            await self._download_images(city, category, all_metadata)

    async def _search_all_sources(
        self,
        city: City,
        category: ImageCategory,
        limit: int
    ) -> List[ImageMetadata]:
        """Run all scrapers in parallel"""
        tasks = []
        for name, scraper in self.scrapers.items():
            task = scraper.search(city, category, limit)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Flatten and filter errors
        all_metadata = []
        for result in results:
            if isinstance(result, list):
                all_metadata.extend(result)
            else:
                print(f"Scraper error: {result}")

        return all_metadata

    async def _download_images(
        self,
        city: City,
        category: ImageCategory,
        metadata_list: List[ImageMetadata]
    ):
        """Download, validate, deduplicate images"""
        output_dir = self.file_manager.get_output_dir(city, category)
        metadata_file = self.file_manager.get_metadata_file(city, category)

        successful = []

        with tqdm(total=len(metadata_list), desc="Downloading") as pbar:
            for metadata in metadata_list:
                # Generate filename
                filename = self.file_manager.generate_filename(
                    metadata, "jpg"
                )
                output_path = output_dir / filename

                # Download
                scraper = self.scrapers[metadata.source]
                success = await scraper.download(metadata, output_path)

                if not success:
                    pbar.update(1)
                    continue

                # Validate
                if not self.validator.is_valid_image(output_path):
                    output_path.unlink()
                    pbar.update(1)
                    continue

                # Deduplicate
                if self.deduplicator.is_duplicate(output_path):
                    output_path.unlink()
                    pbar.update(1)
                    continue

                # Add to deduplicator
                self.deduplicator.add_hash(output_path)

                # Update metadata
                metadata.filename = filename
                metadata.resolution = self.validator.get_resolution(output_path)
                metadata.file_size_bytes = self.validator.get_file_size(output_path)
                metadata.perceptual_hash = self.deduplicator.compute_hash(output_path)

                successful.append(metadata)
                pbar.update(1)

        # Save metadata to CSV
        self._save_metadata(successful, metadata_file)

        print(f"✓ Downloaded {len(successful)}/{len(metadata_list)} images")

    def _save_metadata(
        self,
        metadata_list: List[ImageMetadata],
        output_file: Path
    ):
        """Save metadata to CSV"""
        if not metadata_list:
            return

        with open(output_file, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=metadata_list[0].dict().keys())
            writer.writeheader()
            for metadata in metadata_list:
                writer.writerow(metadata.dict())
```

- [ ] Implement DownloadManager
- [ ] Add parallel scraper execution
- [ ] Add progress bars
- [ ] Add metadata CSV export
- [ ] Add error handling and logging

### 4.2 CLI Interface

**File:** `src/cli.py`

```python
import click
import asyncio
from pathlib import Path
from src.config_loader import ConfigLoader
from src.scrapers.flickr import FlickrScraper
from src.scrapers.bing import BingScraper
from src.scrapers.unsplash import UnsplashScraper
from src.scrapers.satellite import SatelliteScraper
from src.download_manager import DownloadManager
from src.models import ImageCategory

@click.command()
@click.option(
    '--cities',
    default='all',
    help='Comma-separated city names or "all"'
)
@click.option(
    '--sources',
    default='all',
    help='Comma-separated sources (flickr,bing,unsplash,satellite) or "all"'
)
@click.option(
    '--categories',
    default='all',
    help='Comma-separated categories or "all"'
)
@click.option(
    '--limit',
    default=1000,
    type=int,
    help='Images per source per city per category'
)
@click.option(
    '--output-dir',
    default='./datasets',
    type=click.Path(),
    help='Output directory for datasets'
)
@click.option(
    '--config-dir',
    default='./config',
    type=click.Path(),
    help='Configuration directory'
)
@click.option(
    '--resume',
    is_flag=True,
    help='Resume interrupted download'
)
@click.option(
    '--validate-only',
    is_flag=True,
    help='Only validate API keys and configs'
)
def main(cities, sources, categories, limit, output_dir, config_dir, resume, validate_only):
    """Image Dataset Collector for AI Training"""

    # Load configs
    loader = ConfigLoader(Path(config_dir))
    all_cities = loader.load_cities()
    source_configs = loader.load_sources()
    search_terms = loader.load_search_terms()

    # Parse city filter
    if cities == 'all':
        selected_cities = all_cities
    else:
        city_names = [c.strip() for c in cities.split(',')]
        selected_cities = [c for c in all_cities if c.name in city_names]

    # Parse category filter
    if categories == 'all':
        selected_categories = list(ImageCategory)
    else:
        cat_names = [c.strip() for c in categories.split(',')]
        selected_categories = [ImageCategory(c) for c in cat_names]

    # Initialize scrapers
    scrapers = {}

    if sources == 'all' or 'flickr' in sources:
        if source_configs['flickr']['enabled']:
            scrapers['flickr'] = FlickrScraper(source_configs['flickr'])

    if sources == 'all' or 'bing' in sources:
        if source_configs['bing']['enabled']:
            scrapers['bing'] = BingScraper(source_configs['bing'])

    # ... add other scrapers

    # Validate API keys
    print("Validating API keys...")
    for name, scraper in scrapers.items():
        if scraper.validate_api_key():
            print(f"✓ {name}")
        else:
            print(f"✗ {name} - Invalid API key")
            scrapers.pop(name)

    if validate_only:
        return

    if not scrapers:
        print("No valid scrapers available. Check API keys.")
        return

    # Create download manager
    manager = DownloadManager(
        scrapers=scrapers,
        output_dir=Path(output_dir),
        config=source_configs
    )

    # Run downloads
    async def run():
        for city in selected_cities:
            await manager.download_for_city(
                city=city,
                categories=selected_categories,
                limit_per_source=limit
            )

    asyncio.run(run())

    print("\n✓ Download complete!")

if __name__ == '__main__':
    main()
```

- [ ] Implement CLI with click
- [ ] Add all command-line options
- [ ] Add validation mode
- [ ] Add resume capability
- [ ] Test CLI with various options

---

## Phase 5: Testing Strategy

### 5.1 Unit Tests

- [ ] **Config Loader Tests** (`tests/test_config_loader.py`)
  - Valid YAML loading
  - Invalid YAML handling
  - Missing environment variables
  - Invalid city coordinates

- [ ] **Scraper Tests** (`tests/test_scrapers.py`)
  - Mock API responses
  - Test metadata extraction
  - Test error handling
  - Test rate limiting

- [ ] **Utility Tests** (`tests/test_utils.py`)
  - Image validation with corrupt images
  - Deduplication with similar images
  - File manager path generation

### 5.2 Integration Tests

- [ ] **End-to-End Test (Small Scale)**
  - Download 10 images from Flickr for Tbilisi
  - Verify folder structure correct
  - Verify metadata.csv created
  - Verify no duplicates
  - Verify all images valid

- [ ] **Multi-Source Test**
  - Download 10 images each from Flickr and Bing
  - Verify deduplication across sources
  - Verify metadata includes correct source

### 5.3 Smoke Test

- [ ] **Production Test (Limited)**
  - Run with `--limit 50` for Tbilisi, all sources
  - Monitor for errors
  - Check image quality
  - Verify licenses are correct
  - Check total download time

---

## Phase 6: Production Run & Monitoring

### 6.1 Gradual Rollout

- [ ] **Stage 1: Single City, Single Source**
  - Tbilisi + Flickr only
  - Limit: 500 images per category
  - Monitor: Rate limits, errors, quality

- [ ] **Stage 2: Single City, All Sources**
  - Tbilisi + all enabled sources
  - Limit: 500 images per source per category
  - Monitor: Deduplication effectiveness

- [ ] **Stage 3: All Cities, Phased**
  - Run 2-3 cities per day
  - Full limits (1000+ per source)
  - Monitor: Storage usage, bandwidth

### 6.2 Quality Checks

- [ ] Manual review of random sample (100 images per city)
- [ ] Check category accuracy (are "old" images actually old?)
- [ ] Check for inappropriate content
- [ ] Verify geographic accuracy

### 6.3 Optimization

- [ ] Add image quality filtering (blur detection)
- [ ] Add content filtering (NSFW detection if needed)
- [ ] Optimize deduplication performance
- [ ] Add parallel downloads per source

---

## Phase 7: Documentation & Maintenance

### 7.1 Documentation

- [ ] **README.md**
  - Installation instructions
  - API key setup guide
  - Usage examples
  - Troubleshooting

- [ ] **API Documentation**
  - How to add new scrapers
  - Configuration options
  - Data models

### 7.2 Monitoring & Logging

- [ ] Add structured logging (JSON logs)
- [ ] Add error reporting
- [ ] Create dashboard for download statistics
- [ ] Add email notifications for failures

---

## Implementation Timeline

### Week 1: Research & Foundation
- **Days 1-2:** Phase 0 - API Research (CRITICAL)
- **Day 3:** Phase 1 - Project structure and configs
- **Days 4-5:** Phase 2.1-2.2 - Config loader and rate limiter

### Week 2: Core Development
- **Days 1-2:** Phase 2.3-2.4 - Base scraper and utilities
- **Days 3-5:** Phase 3.1 - Flickr scraper + testing

### Week 3: Additional Scrapers
- **Days 1-2:** Phase 3.2 - Bing scraper
- **Day 3:** Phase 3.3 - Unsplash scraper
- **Days 4-5:** Phase 4.1 - Download manager

### Week 4: Integration & Testing
- **Days 1-2:** Phase 4.2 - CLI interface
- **Day 3:** Phase 5 - Testing
- **Days 4-5:** Phase 6.1 - Smoke tests and gradual rollout

### Week 5+: Production & Iteration
- Full dataset collection
- Quality review
- Optimization based on results

---

## Success Metrics

- [ ] **Coverage:** 1000+ images per city per category
- [ ] **Quality:** 100% images meet minimum resolution (1920x1080 OR 1000x1000)
- [ ] **Resolution Distribution:**
  - >50% images at 2K+ resolution (2048px+)
  - >20% images at 4K+ resolution (3840px+)
  - 0% images below Full HD/1000x1000 threshold
- [ ] **Accuracy:** >80% images correctly categorized (manual review)
- [ ] **Efficiency:** Deduplication removes >20% duplicates
- [ ] **Legal:** 100% images have proper license/attribution
- [ ] **Reliability:** <5% download failure rate
- [ ] **File Quality:** Prefer lossless/high-quality JPG (minimal compression artifacts)

---

## Risk Mitigation

### Technical Risks
- **API changes/deprecation:** Build modular scrapers, easy to replace
- **Rate limiting:** Implement proper rate limiting and backoff
- **Download failures:** Add retry logic and resume capability
- **Storage:** Monitor disk usage, implement cleanup if needed

### Legal Risks
- **Copyright:** Only use CC/public domain images, maintain attribution
- **Terms of Service:** Review ToS for each platform
- **Privacy:** Avoid images with identifiable people (if possible)

### Quality Risks
- **Irrelevant results:** Manual review and iterative query refinement
- **Low quality images:** Implement quality filtering
- **Geographic inaccuracy:** Verify with location-based search where possible
- **Resolution insufficiency:**
  - Phase 0 testing MUST verify high-res availability per source
  - Implement strict pre-download resolution filtering
  - Monitor actual downloaded resolutions, adjust sources if needed
  - Some APIs (esp. Flickr) may require premium/paid access for highest resolutions

---

## Anti-Hallucination Checklist

Before moving to next phase:
- [ ] Have I tested this with real data?
- [ ] Have I verified the API actually works as documented?
- [ ] Have I handled error cases?
- [ ] Have I tested edge cases?
- [ ] Can I resume if interrupted?
- [ ] Is the code modular and testable?
- [ ] Have I documented assumptions?

---

## Notes & Learnings

*(To be filled during implementation)*

### Phase 0 Findings
-

### Scraper Performance
-

### Quality Issues
-

### Optimizations Applied
-
