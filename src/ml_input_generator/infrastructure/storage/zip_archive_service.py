"""
ZIP Archive Service.
Infrastructure layer.
"""

import os
from typing import Optional
import zipfile
import zstandard  # Ensure zstandard PyPI library is available
from ml_input_generator.application.interfaces.archive_service import ArchiveService


class ZipArchiveService(ArchiveService):
    """Concrete implementation of ArchiveService using zipfile standard library."""

    def create_zip(
        self,
        source_dir: str,
        target_zip_path: str,
        compression_algorithm: str = "ZSTD",
        compression_level: Optional[int] = None
    ) -> None:
        """Compress all files in source_dir (excluding .gitkeep) into target_zip_path."""
        # Ensure target directory exists
        os.makedirs(os.path.dirname(os.path.abspath(target_zip_path)), exist_ok=True)

        algo_upper = compression_algorithm.upper()

        if algo_upper == "LZMA":
            comp_type = zipfile.ZIP_LZMA
            comp_level = None
        elif algo_upper in ("DEFLATE", "DEFLATED"):
            comp_type = zipfile.ZIP_DEFLATED
            if compression_level is not None:
                comp_level = max(0, min(9, compression_level))
            else:
                comp_level = 6
        else:
            # Default to ZSTD
            comp_type = zipfile.ZIP_ZSTANDARD
            if compression_level is not None:
                comp_level = max(1, min(22, compression_level))
            else:
                comp_level = 3

        with zipfile.ZipFile(target_zip_path, "w", compression=comp_type, compresslevel=comp_level) as zipf:
            for root, _, files in os.walk(source_dir):
                for file in files:
                    # Skip gitkeep files
                    if file == ".gitkeep":
                        continue
                    file_path = os.path.join(root, file)
                    # Store files relative to source_dir inside the archive
                    arcname = os.path.relpath(file_path, start=source_dir)
                    zipf.write(file_path, arcname)
