"""
Excel Dataset Reader.
Infrastructure layer.
"""

import pandas as pd
from gb_input_generator.application.interfaces.dataset_reader import DatasetReader
from gb_input_generator.domain.models.config import Config


class ExcelDatasetReader(DatasetReader):
    """Concrete implementation of DatasetReader to read Excel files."""

    def read(self, path: str, sheet_name: str, config: Config) -> pd.DataFrame:
        """Reads raw Excel file sheet using openpyxl engine."""
        # Note: We load all headers and data as-is.
        # Header filtering and units row removal are handled in the Use Case layer.
        df = pd.read_excel(path, sheet_name=sheet_name, engine="openpyxl")
        return df
