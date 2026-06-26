"""
CSV Dataset Exporter.
Infrastructure layer.
"""

import os
import pandas as pd
from ml_input_generator.application.interfaces.dataset_exporter import DatasetExporter


class CsvDatasetExporter(DatasetExporter):
    """Concrete implementation of DatasetExporter to write CSV files."""

    def export(self, df: pd.DataFrame, target_path: str) -> None:
        """Export DataFrame as a CSV file."""
        os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
        df.to_csv(target_path, index=False, encoding="utf-8")
