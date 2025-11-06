"""Image validation utilities."""

from pathlib import Path
from PIL import Image
from typing import Optional


class ImageValidator:
    """
    Validate images meet resolution and quality requirements.

    Requirements:
    - Full HD: width >= 1920 AND height >= 1080 (any orientation)
    - OR both dimensions >= 1000px
    """

    def __init__(
        self,
        min_width: int = 1920,
        min_height: int = 1080,
        min_either_dimension: int = 1000
    ):
        """
        Initialize validator.

        Args:
            min_width: Minimum width for Full HD (default: 1920)
            min_height: Minimum height for Full HD (default: 1080)
            min_either_dimension: Minimum for both dimensions (default: 1000)
        """
        self.min_width = min_width
        self.min_height = min_height
        self.min_either_dimension = min_either_dimension

    def is_valid_image(self, file_path: Path) -> bool:
        """
        Check if file is valid image and meets resolution requirements.

        Valid if:
        - Full HD: width >= 1920 AND height >= 1080 (landscape/portrait)
        - OR both dimensions >= 1000px

        Args:
            file_path: Path to image file

        Returns:
            True if valid, False otherwise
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

        except Exception as e:
            # Invalid image file
            return False

    def get_resolution(self, file_path: Path) -> Optional[tuple[int, int]]:
        """
        Get image resolution.

        Args:
            file_path: Path to image file

        Returns:
            (width, height) tuple or None if invalid
        """
        try:
            with Image.open(file_path) as img:
                return img.size
        except Exception:
            return None

    def get_file_size(self, file_path: Path) -> Optional[int]:
        """
        Get file size in bytes.

        Args:
            file_path: Path to file

        Returns:
            File size in bytes or None if file doesn't exist
        """
        try:
            return file_path.stat().st_size
        except Exception:
            return None

    def get_megapixels(self, file_path: Path) -> Optional[float]:
        """
        Calculate megapixels for quality assessment.

        Args:
            file_path: Path to image file

        Returns:
            Megapixels or None if invalid
        """
        resolution = self.get_resolution(file_path)
        if resolution:
            width, height = resolution
            return (width * height) / 1_000_000
        return None

    def get_aspect_ratio(self, file_path: Path) -> Optional[float]:
        """
        Get image aspect ratio.

        Args:
            file_path: Path to image file

        Returns:
            Aspect ratio (width/height) or None if invalid
        """
        resolution = self.get_resolution(file_path)
        if resolution:
            width, height = resolution
            return width / height if height > 0 else None
        return None

    def is_landscape(self, file_path: Path) -> Optional[bool]:
        """
        Check if image is landscape orientation.

        Args:
            file_path: Path to image file

        Returns:
            True if landscape, False if portrait, None if invalid
        """
        resolution = self.get_resolution(file_path)
        if resolution:
            width, height = resolution
            return width > height
        return None

    def get_format(self, file_path: Path) -> Optional[str]:
        """
        Get image format (JPEG, PNG, etc.).

        Args:
            file_path: Path to image file

        Returns:
            Format string or None if invalid
        """
        try:
            with Image.open(file_path) as img:
                return img.format
        except Exception:
            return None

    def validate_and_get_info(self, file_path: Path) -> Optional[dict]:
        """
        Validate image and return comprehensive info.

        Args:
            file_path: Path to image file

        Returns:
            Dictionary with image info or None if invalid
        """
        if not self.is_valid_image(file_path):
            return None

        resolution = self.get_resolution(file_path)
        if not resolution:
            return None

        width, height = resolution

        return {
            'valid': True,
            'width': width,
            'height': height,
            'megapixels': self.get_megapixels(file_path),
            'aspect_ratio': self.get_aspect_ratio(file_path),
            'is_landscape': width > height,
            'format': self.get_format(file_path),
            'file_size_bytes': self.get_file_size(file_path),
            'file_size_mb': self.get_file_size(file_path) / 1_000_000 if self.get_file_size(file_path) else None,
            'meets_full_hd': (width >= self.min_width and height >= self.min_height) or (width >= self.min_height and height >= self.min_width),
            'meets_large_square': width >= self.min_either_dimension and height >= self.min_either_dimension
        }
