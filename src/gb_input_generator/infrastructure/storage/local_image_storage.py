"""
Local Image Storage.
Infrastructure layer.
"""

import glob
import os
import random
import shutil
from typing import Optional
from PIL import Image

from gb_input_generator.application.interfaces.image_storage import ImageStorage


class LocalImageStorage(ImageStorage):
    """Concrete implementation of ImageStorage using local filesystem and PIL/shutil."""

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

        search_path = os.path.join(directory, escaped_pattern)
        matches = glob.glob(search_path)

        if matches:
            rel_path = os.path.relpath(matches[0], start=os.getcwd())
            return rel_path.replace("\\", "/")

        return None

    def copy_image(self, src_path: str, dst_path: str) -> None:
        """Copy image from src_path to dst_path, creating directories if needed."""
        os.makedirs(os.path.dirname(os.path.abspath(dst_path)), exist_ok=True)
        shutil.copy2(src_path, dst_path)

    def create_augmented_image(
        self, src_path: str, dst_path: str, enable_rotate: bool, enable_crop: bool
    ) -> None:
        """Loads src_path, applies rotate or crop, and saves it to dst_path."""
        os.makedirs(os.path.dirname(os.path.abspath(dst_path)), exist_ok=True)

        if not os.path.exists(src_path):
            raise FileNotFoundError(f"Source image not found for augmentation: {src_path}")

        # Choose the operation
        ops = []
        if enable_rotate:
            ops.append("rotate")
        if enable_crop:
            ops.append("crop")

        if not ops:
            # No augmentation operations enabled; copy instead
            self.copy_image(src_path, dst_path)
            return

        op = random.choice(ops)

        with Image.open(src_path) as img:
            # Ensure it is in a standard format
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")

            if op == "rotate":
                # Only right angles (90, 180, 270) to prevent black padded regions
                angle = random.choice([90, 180, 270])
                # Transpose is cleaner for right angles
                if angle == 90:
                    aug_img = img.transpose(Image.Transpose.ROTATE_90)
                elif angle == 180:
                    aug_img = img.transpose(Image.Transpose.ROTATE_180)
                else:
                    aug_img = img.transpose(Image.Transpose.ROTATE_270)

            else:  # crop
                width, height = img.size
                
                # Crop at most 25% of dimensions, preserving aspect ratio
                f = random.uniform(0.75, 1.0)
                new_width = int(width * f)
                new_height = int(height * f)

                # Ensure dimensions are at least 1 pixel
                new_width = max(1, new_width)
                new_height = max(1, new_height)

                x = random.randint(0, width - new_width)
                y = random.randint(0, height - new_height)

                # Crop region, dimensions are kept as-is (no resizing back)
                aug_img = img.crop((x, y, x + new_width, y + new_height))

            # Save the augmented image (matching quality/format of source)
            aug_img.save(dst_path)
