"""
Archive service interface.
Application layer.
"""

from abc import ABC, abstractmethod
from typing import Optional


class ArchiveService(ABC):
    """Interface for zipping files for transportation."""

    @abstractmethod
    def create_zip(
        self,
        source_dir: str,
        target_zip_path: str,
        compression_algorithm: str = "ZSTD",
        compression_level: Optional[int] = None
    ) -> None:
        """Compress directory into a ZIP archive."""
        pass
