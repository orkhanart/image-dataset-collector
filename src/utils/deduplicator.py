"""Image deduplication using perceptual hashing."""

import imagehash
from PIL import Image
from pathlib import Path
import json
from typing import Optional


class Deduplicator:
    """
    Detect duplicate images using perceptual hashing.

    Uses pHash (perceptual hash) to detect similar images even if they've been
    resized or slightly modified.
    """

    def __init__(self, hash_size: int = 8, threshold: int = 5):
        """
        Initialize deduplicator.

        Args:
            hash_size: Size of hash (8 = 64-bit hash, larger = more precise)
            threshold: Hamming distance threshold (0 = exact match, 5 = similar)
        """
        self.hash_size = hash_size
        self.threshold = threshold
        self.seen_hashes: set[str] = set()

    def compute_hash(self, image_path: Path) -> str:
        """
        Compute perceptual hash (pHash) for an image.

        Args:
            image_path: Path to image file

        Returns:
            Hex string representation of hash

        Raises:
            Exception: If image cannot be opened
        """
        with Image.open(image_path) as img:
            # Convert to RGB if needed (handles RGBA, grayscale, etc.)
            if img.mode != 'RGB':
                img = img.convert('RGB')

            # Compute perceptual hash
            phash = imagehash.phash(img, hash_size=self.hash_size)
            return str(phash)

    def is_duplicate(self, image_path: Path) -> bool:
        """
        Check if image is duplicate of any seen image.

        Args:
            image_path: Path to image file

        Returns:
            True if duplicate, False if unique
        """
        try:
            img_hash = self.compute_hash(image_path)

            # Check Hamming distance with all seen hashes
            for seen_hash in self.seen_hashes:
                distance = imagehash.hex_to_hash(img_hash) - imagehash.hex_to_hash(seen_hash)
                if distance <= self.threshold:
                    return True

            return False

        except Exception:
            # If we can't hash it, consider it not a duplicate
            return False

    def add_hash(self, image_path: Path) -> bool:
        """
        Add image hash to seen set.

        Args:
            image_path: Path to image file

        Returns:
            True if added successfully, False on error
        """
        try:
            img_hash = self.compute_hash(image_path)
            self.seen_hashes.add(img_hash)
            return True
        except Exception:
            return False

    def check_and_add(self, image_path: Path) -> bool:
        """
        Check if duplicate and add if unique.

        Args:
            image_path: Path to image file

        Returns:
            True if unique (was added), False if duplicate
        """
        if self.is_duplicate(image_path):
            return False

        self.add_hash(image_path)
        return True

    def save_state(self, file_path: Path):
        """
        Save seen hashes to file for resume capability.

        Args:
            file_path: Path to save state file (JSON)
        """
        state = {
            'hash_size': self.hash_size,
            'threshold': self.threshold,
            'seen_hashes': list(self.seen_hashes)
        }

        with open(file_path, 'w') as f:
            json.dump(state, f, indent=2)

    def load_state(self, file_path: Path):
        """
        Load seen hashes from file.

        Args:
            file_path: Path to state file (JSON)

        Raises:
            FileNotFoundError: If state file doesn't exist
            ValueError: If state file is invalid
        """
        if not file_path.exists():
            raise FileNotFoundError(f"State file not found: {file_path}")

        with open(file_path, 'r') as f:
            state = json.load(f)

        # Validate state
        if 'seen_hashes' not in state:
            raise ValueError("Invalid state file: missing 'seen_hashes'")

        self.hash_size = state.get('hash_size', self.hash_size)
        self.threshold = state.get('threshold', self.threshold)
        self.seen_hashes = set(state['seen_hashes'])

    def get_stats(self) -> dict:
        """
        Get deduplicator statistics.

        Returns:
            Dictionary with stats
        """
        return {
            'total_hashes': len(self.seen_hashes),
            'hash_size': self.hash_size,
            'threshold': self.threshold
        }

    def clear(self):
        """Clear all seen hashes."""
        self.seen_hashes.clear()

    def remove_hash(self, image_hash: str):
        """
        Remove a specific hash from seen set.

        Args:
            image_hash: Hash string to remove
        """
        self.seen_hashes.discard(image_hash)
