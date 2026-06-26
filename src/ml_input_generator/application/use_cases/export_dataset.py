"""
Export dataset use case.
Application layer.
"""

import os
import pandas as pd
from ml_input_generator.application.interfaces.dataset_exporter_factory import DatasetExporterFactory


class ExportDatasetUseCase:
    """Use case to save a dataset to disk in multiple formats simultaneously."""

    def __init__(self, factory: DatasetExporterFactory):
        self.factory = factory

    def execute(self, df: pd.DataFrame, output_dir: str, base_name: str = "metadata", formats: list[str] = ["csv", "parquet"]) -> None:
        """Export pandas DataFrame as specified formats (CSV and/or Parquet) into output_dir."""
        os.makedirs(output_dir, exist_ok=True)

        # Export CSV
        if "csv" in formats:
            csv_path = os.path.join(output_dir, f"{base_name}.csv")
            csv_exporter = self.factory.get_exporter("csv")
            csv_exporter.export(df, csv_path)

        # Export Parquet
        if "parquet" in formats:
            parquet_path = os.path.join(output_dir, f"{base_name}.parquet")
            parquet_exporter = self.factory.get_exporter("parquet")
            parquet_exporter.export(df, parquet_path)
