"""Data models for the image dataset collector."""

from pydantic import BaseModel, HttpUrl, Field, field_validator
from datetime import datetime
from enum import Enum
from typing import Optional


class ImageCategory(str, Enum):
    """Image categories for dataset collection."""
    ARCHITECTURE_OLD = "architecture_old"
    ARCHITECTURE_NEW = "architecture_new"
    SKETCH = "sketches"
    SATELLITE = "satellite"


class Coordinates(BaseModel):
    """Geographic coordinates."""
    lat: float = Field(..., ge=-90, le=90, description="Latitude")
    lon: float = Field(..., ge=-180, le=180, description="Longitude")


class BoundingBox(BaseModel):
    """Geographic bounding box for satellite imagery."""
    min_lat: float = Field(..., ge=-90, le=90)
    max_lat: float = Field(..., ge=-90, le=90)
    min_lon: float = Field(..., ge=-180, le=180)
    max_lon: float = Field(..., ge=-180, le=180)

    @field_validator('max_lat')
    @classmethod
    def validate_lat_order(cls, v, info):
        """Ensure max_lat > min_lat."""
        if 'min_lat' in info.data and v <= info.data['min_lat']:
            raise ValueError('max_lat must be greater than min_lat')
        return v

    @field_validator('max_lon')
    @classmethod
    def validate_lon_order(cls, v, info):
        """Ensure max_lon > min_lon."""
        if 'min_lon' in info.data and v <= info.data['min_lon']:
            raise ValueError('max_lon must be greater than min_lon')
        return v


class City(BaseModel):
    """City configuration."""
    name: str
    country: str
    coordinates: Coordinates
    search_terms: dict[str, list[str]]
    bounding_box: Optional[BoundingBox] = None


class ImageMetadata(BaseModel):
    """Metadata for a downloaded image."""
    source: str = Field(..., description="Source scraper (flickr, bing, unsplash, etc.)")
    city: str = Field(..., description="City name")
    category: ImageCategory
    url: HttpUrl = Field(..., description="Original image URL")
    filename: str = Field(..., description="Downloaded filename")
    download_date: datetime = Field(default_factory=datetime.now)
    license: Optional[str] = None
    author: Optional[str] = None
    resolution: Optional[tuple[int, int]] = None
    file_size_bytes: Optional[int] = None
    perceptual_hash: Optional[str] = None
    original_id: Optional[str] = None  # Source-specific ID for deduplication

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            HttpUrl: lambda v: str(v)
        }


class DownloadState(BaseModel):
    """State tracking for resume capability."""
    city: str
    category: str
    source: str
    completed_ids: set[str] = Field(default_factory=set)
    last_updated: datetime = Field(default_factory=datetime.now)
    total_downloaded: int = 0
    total_failed: int = 0

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class SourceConfig(BaseModel):
    """Configuration for a data source."""
    enabled: bool = True
    api_key_env: str
    rate_limit: int  # requests per hour or per month depending on source
    batch_size: int
    min_width: int = 1920
    min_height: int = 1080
    min_either_dimension: int = 1000


class FlickrConfig(SourceConfig):
    """Flickr-specific configuration."""
    api_secret_env: str
    preferred_sizes: list[str] = ["Original", "Large 2048", "Large 1600"]
    licenses: list[str] = ["4", "5", "7", "9", "10"]  # CC and public domain


class BingConfig(SourceConfig):
    """Bing-specific configuration."""
    size_filter: str = "Large"
    image_type: str = "Photo"


class UnsplashConfig(SourceConfig):
    """Unsplash-specific configuration."""
    download_size: str = "full"


class SatelliteConfig(SourceConfig):
    """Satellite imagery configuration."""
    provider: str = "sentinel"
    zoom_levels: list[int] = [16, 17, 18]
    tile_format: str = "png"
    tile_size: int = 512
    min_resolution: int = 2048
