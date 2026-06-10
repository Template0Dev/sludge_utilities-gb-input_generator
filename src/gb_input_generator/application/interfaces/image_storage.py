"""
Image storage interface.
Application layer.
"""

from abc import ABC, abstractmethod
from typing import Optional


class ImageStorage(ABC):
    """Interface for verifying, searching, copying, and augmenting images on filesystem."""

    @abstractmethod
    def find_image(self, directory: str, pattern: str) -> Optional[str]:
        """
        Search for an image in directory matching the pattern.
        Returns the relative path from project root if found, else None.
        """
        pass

    @abstractmethod
    def copy_image(self, src_path: str, dst_path: str) -> None:
        """Copy an image from src_path to dst_path."""
        pass

    @abstractmethod
    def create_augmented_image(
        self, src_path: str, dst_path: str, enable_rotate: bool, enable_crop: bool
    ) -> None:
        """
        Generate an augmented version of image at src_path and save it to dst_path.
        Applies rotation and/or cropping based on active flags.
        """
        pass
