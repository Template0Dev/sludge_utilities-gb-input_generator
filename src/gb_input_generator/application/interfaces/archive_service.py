"""
Archive service interface.
Application layer.
"""

from abc import ABC, abstractmethod


class ArchiveService(ABC):
    """Interface for zipping files for transportation."""

    @abstractmethod
    def create_zip(self, source_dir: str, target_zip_path: str) -> None:
        """Compress directory into a ZIP archive."""
        pass
