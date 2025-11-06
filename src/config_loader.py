"""Configuration loader for YAML config files."""

import yaml
import os
from pathlib import Path
from typing import Optional
from src.models import City, ImageCategory


class ConfigLoader:
    """Load and validate configuration from YAML files."""

    def __init__(self, config_dir: Path):
        """
        Initialize config loader.

        Args:
            config_dir: Path to configuration directory
        """
        self.config_dir = Path(config_dir)
        if not self.config_dir.exists():
            raise FileNotFoundError(f"Config directory not found: {config_dir}")

    def load_cities(self) -> list[City]:
        """
        Load and validate cities from cities.yaml.

        Returns:
            List of City objects

        Raises:
            FileNotFoundError: If cities.yaml not found
            ValueError: If YAML is invalid or validation fails
        """
        cities_file = self.config_dir / "cities.yaml"
        if not cities_file.exists():
            raise FileNotFoundError(f"Cities config not found: {cities_file}")

        try:
            with open(cities_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data or 'cities' not in data:
                raise ValueError("Invalid cities.yaml: missing 'cities' key")

            cities = []
            for city_data in data['cities']:
                try:
                    city = City(**city_data)
                    cities.append(city)
                except Exception as e:
                    raise ValueError(f"Invalid city config for {city_data.get('name', 'unknown')}: {e}")

            return cities

        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in cities.yaml: {e}")

    def load_sources(self) -> dict:
        """
        Load sources configuration from sources.yaml.

        Returns:
            Dictionary of source configurations

        Raises:
            FileNotFoundError: If sources.yaml not found
            ValueError: If YAML is invalid
        """
        sources_file = self.config_dir / "sources.yaml"
        if not sources_file.exists():
            raise FileNotFoundError(f"Sources config not found: {sources_file}")

        try:
            with open(sources_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data or 'sources' not in data:
                raise ValueError("Invalid sources.yaml: missing 'sources' key")

            return data['sources']

        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in sources.yaml: {e}")

    def load_search_terms(self) -> dict:
        """
        Load search terms configuration from search_terms.yaml.

        Returns:
            Dictionary of search terms by category

        Raises:
            FileNotFoundError: If search_terms.yaml not found
            ValueError: If YAML is invalid
        """
        search_file = self.config_dir / "search_terms.yaml"
        if not search_file.exists():
            raise FileNotFoundError(f"Search terms config not found: {search_file}")

        try:
            with open(search_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data or 'categories' not in data:
                raise ValueError("Invalid search_terms.yaml: missing 'categories' key")

            return data['categories']

        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in search_terms.yaml: {e}")

    def validate_env_vars(self, sources: dict) -> dict[str, bool]:
        """
        Check which API keys are available in environment.

        Args:
            sources: Sources configuration dictionary

        Returns:
            Dictionary mapping source name to availability (True/False)
        """
        availability = {}

        for source_name, config in sources.items():
            if not config.get('enabled', True):
                availability[source_name] = False
                continue

            # Check required API key
            api_key_env = config.get('api_key_env')
            if not api_key_env:
                availability[source_name] = False
                continue

            has_key = bool(os.getenv(api_key_env))

            # Check API secret if required (e.g., Flickr)
            api_secret_env = config.get('api_secret_env')
            if api_secret_env:
                has_secret = bool(os.getenv(api_secret_env))
                availability[source_name] = has_key and has_secret
            else:
                availability[source_name] = has_key

        return availability

    def get_enabled_sources(self, sources: dict) -> list[str]:
        """
        Get list of enabled sources with valid API keys.

        Args:
            sources: Sources configuration dictionary

        Returns:
            List of source names that are enabled and have valid API keys
        """
        availability = self.validate_env_vars(sources)
        return [name for name, available in availability.items() if available]

    def get_source_config(self, sources: dict, source_name: str) -> Optional[dict]:
        """
        Get configuration for a specific source.

        Args:
            sources: Sources configuration dictionary
            source_name: Name of the source (e.g., 'flickr', 'bing')

        Returns:
            Source configuration dictionary or None if not found
        """
        return sources.get(source_name)

    def get_category_keywords(self, search_terms: dict, category: ImageCategory) -> list[str]:
        """
        Get search keywords for a specific category.

        Args:
            search_terms: Search terms configuration
            category: Image category

        Returns:
            List of keywords for the category
        """
        category_data = search_terms.get(category.value, {})
        return category_data.get('keywords', [])

    def get_category_excludes(self, search_terms: dict, category: ImageCategory) -> list[str]:
        """
        Get exclude terms for a specific category.

        Args:
            search_terms: Search terms configuration
            category: Image category

        Returns:
            List of terms to exclude for the category
        """
        category_data = search_terms.get(category.value, {})
        return category_data.get('exclude', [])
