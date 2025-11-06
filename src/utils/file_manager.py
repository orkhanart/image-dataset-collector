"""File management utilities."""

from pathlib import Path
from datetime import datetime
from src.models import City, ImageCategory, ImageMetadata
import csv


class FileManager:
    """Manage file organization and paths for downloaded images."""

    def __init__(self, base_dir: Path):
        """
        Initialize file manager.

        Args:
            base_dir: Base directory for datasets
        """
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _sanitize_path_component(self, component: str) -> str:
        """
        Sanitize a path component to prevent path traversal attacks.

        Args:
            component: Path component to sanitize

        Returns:
            Sanitized path component

        Raises:
            ValueError: If component is empty after sanitization
        """
        # Remove path separators and parent directory references
        sanitized = component.replace('/', '_').replace('\\', '_')
        sanitized = sanitized.replace('..', '_')

        # Remove other dangerous characters
        dangerous_chars = ['<', '>', ':', '"', '|', '?', '*', '\0', '\n', '\r', '\t']
        for char in dangerous_chars:
            sanitized = sanitized.replace(char, '_')

        # Strip whitespace
        sanitized = sanitized.strip()

        # Ensure not empty
        if not sanitized:
            raise ValueError(f"Path component '{component}' becomes empty after sanitization")

        return sanitized

    def get_output_dir(self, city: City, category: ImageCategory) -> Path:
        """
        Get output directory for city/category.

        Structure: base_dir/CityName/category_name/

        Args:
            city: City object
            category: Image category

        Returns:
            Path to output directory

        Raises:
            ValueError: If path would escape base directory
        """
        # Sanitize city name to prevent path traversal
        safe_city_name = self._sanitize_path_component(city.name)

        # Build path
        output_dir = self.base_dir / safe_city_name / category.value

        # Verify the resolved path is still within base_dir
        resolved_output = output_dir.resolve()
        try:
            resolved_output.relative_to(self.base_dir)
        except ValueError:
            raise ValueError(
                f"Security: Path '{city.name}' attempts to escape base directory. "
                f"Resolved to: {resolved_output}, Base: {self.base_dir}"
            )

        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    def get_metadata_file(self, city: City, category: ImageCategory) -> Path:
        """
        Get path to metadata CSV file.

        Args:
            city: City object
            category: Image category

        Returns:
            Path to metadata.csv
        """
        return self.get_output_dir(city, category) / "metadata.csv"

    def get_state_file(self, city: City, category: ImageCategory, source: str) -> Path:
        """
        Get path to state file for resume capability.

        Args:
            city: City object
            category: Image category
            source: Source name

        Returns:
            Path to state file
        """
        output_dir = self.get_output_dir(city, category)
        return output_dir / f".state_{source}.json"

    def get_dedup_state_file(self, city: City, category: ImageCategory) -> Path:
        """
        Get path to deduplication state file.

        Args:
            city: City object
            category: Image category

        Returns:
            Path to deduplication state file
        """
        output_dir = self.get_output_dir(city, category)
        return output_dir / ".dedup_state.json"

    def generate_filename(
        self,
        metadata: ImageMetadata,
        extension: str = "jpg"
    ) -> str:
        """
        Generate unique filename for image.

        Format: source_id_timestamp.ext
        Example: bing_abc123_20250105_143022.jpg

        Args:
            metadata: Image metadata
            extension: File extension (without dot)

        Returns:
            Generated filename
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]  # Remove last 3 microsecond digits

        # Use original_id if available, otherwise use timestamp
        if metadata.original_id:
            safe_id = self._sanitize_filename(metadata.original_id)
            filename = f"{metadata.source}_{safe_id}_{timestamp}.{extension}"
        else:
            filename = f"{metadata.source}_{timestamp}.{extension}"

        return filename

    def _sanitize_filename(self, name: str) -> str:
        """
        Sanitize string for use in filename (security-hardened).

        Args:
            name: String to sanitize

        Returns:
            Sanitized string safe for use in filenames

        Raises:
            ValueError: If name becomes empty after sanitization
        """
        # Remove path separators first (critical for security)
        name = name.replace('/', '_').replace('\\', '_')
        name = name.replace('..', '_')

        # Remove or replace invalid filename characters
        invalid_chars = '<>:"|?*\0\n\r\t'
        for char in invalid_chars:
            name = name.replace(char, '_')

        # Only allow alphanumeric, dash, underscore, dot
        sanitized = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in name)

        # Strip leading/trailing dots and underscores (security risk on some systems)
        sanitized = sanitized.strip('._')

        # Limit length
        max_length = 50
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]

        # Ensure not empty
        if not sanitized:
            raise ValueError(f"Filename '{name}' becomes empty after sanitization")

        return sanitized

    def _sanitize_csv_field(self, value: str | None) -> str:
        """
        Sanitize CSV field to prevent formula injection attacks.

        Args:
            value: Field value to sanitize

        Returns:
            Sanitized value safe for CSV
        """
        if not value:
            return ''

        value_str = str(value)

        # If starts with dangerous character that could trigger formula execution
        # in Excel/LibreOffice, prefix with single quote
        dangerous_prefixes = ['=', '+', '-', '@', '\t', '\r', '|']

        if value_str and value_str[0] in dangerous_prefixes:
            # Prefix with single quote to force text interpretation
            return "'" + value_str

        return value_str

    def save_metadata_csv(
        self,
        metadata_list: list[ImageMetadata],
        output_file: Path,
        append: bool = False
    ):
        """
        Save metadata to CSV file with injection protection.

        Args:
            metadata_list: List of ImageMetadata objects
            output_file: Path to output CSV file
            append: If True, append to existing file
        """
        if not metadata_list:
            return

        mode = 'a' if append else 'w'
        file_exists = output_file.exists()

        with open(output_file, mode, newline='', encoding='utf-8') as f:
            # Get fieldnames from first item
            fieldnames = [
                'source', 'city', 'category', 'url', 'filename',
                'download_date', 'license', 'author', 'resolution',
                'file_size_bytes', 'perceptual_hash', 'original_id'
            ]

            writer = csv.DictWriter(f, fieldnames=fieldnames)

            # Write header if new file or not appending
            if not append or not file_exists:
                writer.writeheader()

            # Write rows with CSV injection protection
            for metadata in metadata_list:
                row = {
                    'source': self._sanitize_csv_field(metadata.source),
                    'city': self._sanitize_csv_field(metadata.city),
                    'category': self._sanitize_csv_field(metadata.category.value),
                    'url': self._sanitize_csv_field(str(metadata.url)),
                    'filename': self._sanitize_csv_field(metadata.filename),
                    'download_date': metadata.download_date.isoformat(),
                    'license': self._sanitize_csv_field(metadata.license),
                    'author': self._sanitize_csv_field(metadata.author),
                    'resolution': f"{metadata.resolution[0]}x{metadata.resolution[1]}" if metadata.resolution else '',
                    'file_size_bytes': metadata.file_size_bytes or '',
                    'perceptual_hash': metadata.perceptual_hash or '',
                    'original_id': self._sanitize_csv_field(metadata.original_id)
                }
                writer.writerow(row)

    def load_metadata_csv(self, input_file: Path) -> list[dict]:
        """
        Load metadata from CSV file.

        Args:
            input_file: Path to CSV file

        Returns:
            List of metadata dictionaries
        """
        if not input_file.exists():
            return []

        metadata_list = []
        with open(input_file, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                metadata_list.append(row)

        return metadata_list

    def get_existing_ids(self, city: City, category: ImageCategory, source: str) -> set[str]:
        """
        Get set of already downloaded image IDs for a source.

        Args:
            city: City object
            category: Image category
            source: Source name

        Returns:
            Set of original_ids that have been downloaded
        """
        metadata_file = self.get_metadata_file(city, category)
        existing_ids = set()

        if metadata_file.exists():
            metadata_list = self.load_metadata_csv(metadata_file)
            for meta in metadata_list:
                if meta.get('source') == source and meta.get('original_id'):
                    existing_ids.add(meta['original_id'])

        return existing_ids

    def count_images(self, city: City, category: ImageCategory) -> int:
        """
        Count number of images in a city/category directory.

        Args:
            city: City object
            category: Image category

        Returns:
            Number of images
        """
        output_dir = self.get_output_dir(city, category)

        # Count image files
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp'}
        count = sum(1 for f in output_dir.iterdir()
                   if f.is_file() and f.suffix.lower() in image_extensions)

        return count
