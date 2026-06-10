"""
Image storage interface.
Application layer.
"""

from abc import ABC, abstractmethod
from typing import Optional


class ImageStorage(ABC):
    """Interface for verifying and searching images on filesystem."""

    @abstractmethod
    def find_image(self, directory: str, pattern: str) -> Optional[str]:
        """
        Search for an image in directory matching the pattern.
        Returns the relative path from project root if found, else None.
        """
        pass
