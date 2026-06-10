"""
Dataset reader interface.
Application layer.
"""

from abc import ABC, abstractmethod
import pandas as pd
from gb_input_generator.domain.models.config import Config


class DatasetReader(ABC):
    """Interface for reading datasets (Excel sheets)."""

    @abstractmethod
    def read(self, path: str, sheet_name: str, config: Config) -> pd.DataFrame:
        """Read and parse data from excel file."""
        pass
