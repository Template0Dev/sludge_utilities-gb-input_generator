"""
ZIP Archive Service.
Infrastructure layer.
"""

import os
import zipfile
from gb_input_generator.application.interfaces.archive_service import ArchiveService


class ZipArchiveService(ArchiveService):
    """Concrete implementation of ArchiveService using zipfile standard library."""

    def create_zip(self, source_dir: str, target_zip_path: str) -> None:
        """Compress all files in source_dir (excluding .gitkeep) into target_zip_path."""
        # Ensure target directory exists
        os.makedirs(os.path.dirname(os.path.abspath(target_zip_path)), exist_ok=True)

        with zipfile.ZipFile(target_zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(source_dir):
                for file in files:
                    # Skip gitkeep files
                    if file == ".gitkeep":
                        continue
                    file_path = os.path.join(root, file)
                    # Store files relative to source_dir inside the archive
                    arcname = os.path.relpath(file_path, start=source_dir)
                    zipf.write(file_path, arcname)
