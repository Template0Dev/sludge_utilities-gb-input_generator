"""
Export dataset use case.
Application layer.
"""

import os
import pandas as pd
from gb_input_generator.application.interfaces.dataset_exporter_factory import DatasetExporterFactory


class ExportDatasetUseCase:
    """Use case to save a dataset to disk in multiple formats simultaneously."""

    def __init__(self, factory: DatasetExporterFactory):
        self.factory = factory

    def execute(self, df: pd.DataFrame, output_dir: str, base_name: str = "metadata") -> None:
        """Export pandas DataFrame as both CSV and Parquet files into output_dir."""
        os.makedirs(output_dir, exist_ok=True)

        # Export CSV
        csv_path = os.path.join(output_dir, f"{base_name}.csv")
        csv_exporter = self.factory.get_exporter("csv")
        csv_exporter.export(df, csv_path)

        # Export Parquet
        parquet_path = os.path.join(output_dir, f"{base_name}.parquet")
        parquet_exporter = self.factory.get_exporter("parquet")
        parquet_exporter.export(df, parquet_path)
