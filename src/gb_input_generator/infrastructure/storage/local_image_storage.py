"""
Local Image Storage.
Infrastructure layer.
"""

import glob
import os
from typing import Optional
from gb_input_generator.application.interfaces.image_storage import ImageStorage


class LocalImageStorage(ImageStorage):
    """Concrete implementation of ImageStorage using local filesystem and glob matching."""

    def find_image(self, directory: str, pattern: str) -> Optional[str]:
        """Search local directory for files matching the pattern. Returns project-relative path."""
        if not os.path.isdir(directory):
            return None

        # Escape special glob characters in the pattern (like square brackets),
        # but preserve the trailing ".*" wildcard so we can match file extensions.
        if pattern.endswith(".*"):
            escaped_pattern = glob.escape(pattern[:-2]) + ".*"
        else:
            escaped_pattern = glob.escape(pattern)

        # Build full search path pattern
        search_path = os.path.join(directory, escaped_pattern)
        matches = glob.glob(search_path)

        if matches:
            # Return relative path from current working directory (project root)
            # Ensure it is normalized with forward slashes
            rel_path = os.path.relpath(matches[0], start=os.getcwd())
            return rel_path.replace("\\", "/")

        return None
