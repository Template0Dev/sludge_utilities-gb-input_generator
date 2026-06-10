"""
Generate dataset use case.
Application layer.
"""

import os
from typing import Any, List, Set
import pandas as pd

from gb_input_generator.domain.models.config import Config
from gb_input_generator.domain.services.image_mapper import get_image_filename_pattern
from gb_input_generator.application.interfaces.dataset_reader import DatasetReader
from gb_input_generator.application.interfaces.image_storage import ImageStorage
from gb_input_generator.application.use_cases.export_dataset import ExportDatasetUseCase


class GenerateDatasetUseCase:
    """Use case to load Excel data, map images, filter columns, and export to CSV/Parquet."""

    def __init__(
        self,
        dataset_reader: DatasetReader,
        image_storage: ImageStorage,
        export_use_case: ExportDatasetUseCase,
        logger: Any
    ):
        self.dataset_reader = dataset_reader
        self.image_storage = image_storage
        self.export_use_case = export_use_case
        self.logger = logger

    def execute(self, excel_path: str, sheet_name: str, config: Config, output_dir: str) -> List[str]:
        """
        Execute the dataset generation.
        Returns a list of ignored column names.
        """
        self.logger.info(f"Starting dataset generation from {excel_path} (sheet: {sheet_name})")

        if not os.path.exists(excel_path):
            self.logger.error(f"Excel input file not found at {excel_path}")
            raise FileNotFoundError(f"Excel file not found at {excel_path}")

        # 1. Load dataset
        df = self.dataset_reader.read(excel_path, sheet_name, config)
        if df.empty:
            self.logger.warning("Loaded Excel sheet is empty")
            return []

        # 2. Skip units row if detected (usually contains non-numeric strings like "м" or "%")
        # In our spreadsheet example, row index 0 contains the units.
        # We will drop it and reset the index.
        if len(df) > 0:
            first_row = df.iloc[0]
            # Simple check if first row contains common unit strings
            if any(isinstance(val, str) and val in ("м", "%", "мг/см^3", "абс. %") for val in first_row):
                self.logger.info("Units row detected and removed from dataset values")
                df = df.iloc[1:].reset_index(drop=True)

        # 3. Identify and rename columns based on rename_mapping
        rename_map = config.dataset.rename_mapping
        excel_columns = list(df.columns)
        ignored_cols: List[str] = []
        columns_to_keep: List[str] = []
        rename_dict: dict[str, str] = {}

        for col in excel_columns:
            if col in rename_map:
                columns_to_keep.append(col)
                rename_dict[col] = rename_map[col]
            else:
                ignored_cols.append(col)
                self.logger.warning(f"Header '{col}' found in file but not in config rename_mapping. Ignored.")

        # Keep only mapped columns and rename them
        df = df[columns_to_keep].rename(columns=rename_dict)

        # 4. Verify start and end intervals are present in the mapped columns
        if "interval_start" not in df.columns or "interval_end" not in df.columns:
            self.logger.error("Mapped target_props must contain mappings for 'interval_start' and 'interval_end'")
            raise ValueError(
                "Config's rename_mapping must specify mappings for 'interval_start' and 'interval_end' "
                "to allow image mapping by interval."
            )

        # 5. Coerce intervals to integers and drop rows without valid intervals
        df["interval_start"] = pd.to_numeric(df["interval_start"], errors="coerce")
        df["interval_end"] = pd.to_numeric(df["interval_end"], errors="coerce")
        df = df.dropna(subset=["interval_start", "interval_end"])
        df["interval_start"] = df["interval_start"].astype(int)
        df["interval_end"] = df["interval_end"].astype(int)

        # 6. Map sludge and LBA images by interval
        sludge_paths: List[str] = []
        lba_paths: List[str] = []

        sludge_prefix = config.dataset.images.sludge_file_name_mapping
        lba_prefix = config.dataset.images.lba_file_name_mapping

        sludge_dir = "input/images-sludge"
        lba_dir = "input/images-lba"

        for _, row in df.iterrows():
            start = int(row["interval_start"])
            end = int(row["interval_end"])

            # Map Sludge
            sludge_pattern = get_image_filename_pattern(sludge_prefix, start, end)
            sludge_path = self.image_storage.find_image(sludge_dir, sludge_pattern)
            if not sludge_path:
                self.logger.warning(f"Sludge image not found for interval {start}-{end}")
                sludge_paths.append("")
            else:
                sludge_paths.append(sludge_path)

            # Map LBA
            lba_pattern = get_image_filename_pattern(lba_prefix, start, end)
            lba_path = self.image_storage.find_image(lba_dir, lba_pattern)
            if not lba_path:
                self.logger.warning(f"LBA image not found for interval {start}-{end}")
                lba_paths.append("")
            else:
                lba_paths.append(lba_path)

        df["sludge_image_path"] = sludge_paths
        df["lba_image_path"] = lba_paths

        # 7. Export dataset simultaneously to CSV and Parquet
        self.export_use_case.execute(df, output_dir, "metadata")
        self.logger.info("Dataset generated and exported successfully as metadata.csv and metadata.parquet")

        return ignored_cols
