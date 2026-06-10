"""
Dataset domain models.
Domain layer.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional


@dataclass
class DatasetRecord:
    """Represents a single record in the generated dataset."""
    properties: Dict[str, Any] = field(default_factory=dict)
    sludge_image_path: Optional[str] = None
    lba_image_path: Optional[str] = None
    is_augmented: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert record to a flat dictionary for DataFrame row conversion."""
        flat = dict(self.properties)
        flat["sludge_image_path"] = self.sludge_image_path if self.sludge_image_path is not None else ""
        flat["lba_image_path"] = self.lba_image_path if self.lba_image_path is not None else ""
        flat["is_augmented"] = self.is_augmented
        return flat
