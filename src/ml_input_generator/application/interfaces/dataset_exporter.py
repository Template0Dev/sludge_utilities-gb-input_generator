"""
Dataset exporter interface.
Application layer.
"""

from abc import ABC, abstractmethod
import pandas as pd


class DatasetExporter(ABC):
    """Interface for exporting datasets to disk."""

    @abstractmethod
    def export(self, df: pd.DataFrame, target_path: str) -> None:
        """Export pandas DataFrame to the target path."""
        pass
