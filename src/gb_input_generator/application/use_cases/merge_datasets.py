"""
Merge datasets usecase.
Application layer.
"""

import os
from typing import Any, List
import pandas as pd
from gb_input_generator.application.use_cases.export_dataset import ExportDatasetUseCase


class MergeDatasetsUseCase:
    """Use case to merge multiple CSV or Parquet files into a single master dataset."""

    def __init__(self, export_use_case: ExportDatasetUseCase, logger: Any):
        self.export_use_case = export_use_case
        self.logger = logger

    def execute(self, file_paths: List[str], output_dir: str, base_name: str = "merged_metadata") -> None:
        """Merge a list of file paths (CSV or Parquet) and save the merged result in output_dir."""
        if not file_paths:
            self.logger.warning("No file paths provided for merging")
            return

        self.logger.info(f"Merging {len(file_paths)} datasets: {file_paths}")

        dfs = []
        for path in file_paths:
            if not os.path.exists(path):
                self.logger.warning(f"File not found for merging: {path}")
                continue

            try:
                if path.endswith(".csv"):
                    df = pd.read_csv(path)
                elif path.endswith(".parquet"):
                    df = pd.read_parquet(path)
                else:
                    self.logger.warning(f"Unsupported file format for merge: {path}. Skipping.")
                    continue
                dfs.append(df)
            except Exception as e:
                self.logger.error(f"Error reading {path} for merge: {e}")

        if not dfs:
            self.logger.error("No valid datasets could be loaded to merge")
            raise ValueError("No valid datasets loaded to merge")

        merged_df = pd.concat(dfs, ignore_index=True)
        # Drop duplicates if completely identical
        merged_df = merged_df.drop_duplicates().reset_index(drop=True)

        self.export_use_case.execute(merged_df, output_dir, base_name)
        self.logger.info(f"Merged dataset saved to {output_dir} as {base_name}.csv and {base_name}.parquet")
