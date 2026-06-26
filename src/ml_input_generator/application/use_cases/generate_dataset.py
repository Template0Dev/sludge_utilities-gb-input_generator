"""
Generate dataset usecase.
Application layer.
"""

import os
from typing import Any, List, Optional
import numpy as np
import pandas as pd
from cuid2 import cuid_wrapper

from ml_input_generator.domain.models.config import Config
from ml_input_generator.domain.services.image_mapper import get_image_filename_pattern
from ml_input_generator.domain.services.input_folder import resolve_input_folder
from ml_input_generator.application.interfaces.dataset_reader import DatasetReader
from ml_input_generator.application.interfaces.image_storage import ImageStorage
from ml_input_generator.application.use_cases.export_dataset import ExportDatasetUseCase


class GenerateDatasetUseCase:
    """Use case to load Excel data, copy/rename images, run augmentation, and export."""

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
        self.cuid_generator = cuid_wrapper()

    def execute(
        self,
        excel_path: str,
        sheet_name: str,
        config: Config,
        output_dir: str,
        subfolder: str = "",
        replace_nan: Optional[bool] = None
    ) -> List[str]:
        """
        Execute dataset generation with image copying, renaming, and augmentation.
        Returns a list of ignored column names.
        """
        self.logger.info(f"Starting dataset generation from {excel_path}")

        if not os.path.exists(excel_path):
            self.logger.error(f"Excel input file not found at {excel_path}")
            raise FileNotFoundError(f"Excel file not found at {excel_path}")

        # 1. Load dataset
        df = self.dataset_reader.read(excel_path, sheet_name, config)
        if df.empty:
            self.logger.warning("Loaded Excel sheet is empty")
            return []

        # 2. Skip units row if detected
        if len(df) > 0:
            first_row = df.iloc[0]
            if any(isinstance(val, str) and val in ("м", "%", "мг/см^3", "абс. %") for val in first_row):
                self.logger.info("Units row detected and removed from dataset values")
                df = df.iloc[1:].reset_index(drop=True)

        # 3. Filter and rename columns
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

        df = df[columns_to_keep].rename(columns=rename_dict)

        # Replace empty/not-available values with NaN if enabled
        should_replace_nan = replace_nan if replace_nan is not None else config.dataset.replace_nan
        if should_replace_nan:
            target_vals = config.dataset.values_to_replace
            for col in df.columns:
                df[col] = df[col].apply(lambda x: np.nan if (str(x).strip() in target_vals or x in target_vals) else x)

        # 4. Verify intervals and well_id are mapped
        required_cols = {"interval_start", "interval_end", "well_id"}
        missing_req = required_cols - set(df.columns)
        if missing_req:
            self.logger.error(f"Mapped rename_mapping is missing required columns: {missing_req}")
            raise ValueError(f"Rename mapping must contain mappings for: {missing_req}")

        # Coerce intervals and well_id to numeric
        df["interval_start"] = pd.to_numeric(df["interval_start"], errors="coerce")
        df["interval_end"] = pd.to_numeric(df["interval_end"], errors="coerce")
        df["well_id"] = pd.to_numeric(df["well_id"], errors="coerce")
        df = df.dropna(subset=["interval_start", "interval_end", "well_id"])
        
        df["interval_start"] = df["interval_start"].astype(int)
        df["interval_end"] = df["interval_end"].astype(int)
        df["well_id"] = df["well_id"].astype(int)

        # 5. Process records and copy/rename images
        sludge_prefix = config.dataset.images.sludge_file_name_mapping
        lba_prefix = config.dataset.images.lba_file_name_mapping

        input_folder = resolve_input_folder(config.dataset.input_folder)
        if input_folder != config.dataset.input_folder:
            self.logger.warning(
                f"Input folder '{config.dataset.input_folder}' is invalid; using '{input_folder}'"
            )
        input_base = os.path.join(input_folder, subfolder) if subfolder else input_folder
        output_base = os.path.join(output_dir, subfolder) if (subfolder and not output_dir.endswith(subfolder)) else output_dir

        sludge_dir = os.path.join(input_base, config.dataset.images.images_sludge_folder)
        lba_dir = os.path.join(input_base, config.dataset.images.images_lba_folder)

        output_sludge_dir = os.path.join(output_base, config.dataset.images.images_sludge_folder)
        output_lba_dir = os.path.join(output_base, config.dataset.images.images_lba_folder)
        output_sludge_aug_dir = os.path.join(output_base, config.dataset.images.images_sludge_augmented_folder)
        output_lba_aug_dir = os.path.join(output_base, config.dataset.images.images_lba_augmented_folder)

        os.makedirs(output_sludge_dir, exist_ok=True)
        os.makedirs(output_lba_dir, exist_ok=True)

        processed_rows: List[dict] = []
        real_rows_with_images: List[dict] = []

        for _, row in df.iterrows():
            row_dict = row.to_dict()
            well_id = int(row_dict["well_id"])
            start = int(row_dict["interval_start"])
            end = int(row_dict["interval_end"])

            # Find original images
            sludge_pattern = get_image_filename_pattern(sludge_prefix, start, end)
            orig_sludge_path = self.image_storage.find_image(sludge_dir, sludge_pattern)

            lba_pattern = get_image_filename_pattern(lba_prefix, start, end)
            orig_lba_path = self.image_storage.find_image(lba_dir, lba_pattern)

            # Skip rows with no images (neither sludge nor lba is found)
            if not orig_sludge_path and not orig_lba_path:
                self.logger.warning(f"Skipping row for well {well_id} interval {start}-{end}: no images found on disk")
                continue

            # Process Sludge
            new_sludge_path = ""
            if orig_sludge_path:
                ext = os.path.splitext(orig_sludge_path)[1].lstrip('.')
                if not ext:
                    ext = "png"
                cuid = self.cuid_generator()
                filename = f"{well_id}-sludge-{start}_{end}-{cuid}.{ext}"
                dst_path = os.path.join(output_sludge_dir, filename).replace("\\", "/")
                
                try:
                    self.image_storage.copy_image(orig_sludge_path, dst_path)
                    new_sludge_path = os.path.join(config.dataset.images.images_sludge_folder, filename).replace("\\", "/")
                except Exception as e:
                    self.logger.error(f"Failed to copy sludge image {orig_sludge_path}: {e}")

            # Process LBA
            new_lba_path = ""
            if orig_lba_path:
                ext = os.path.splitext(orig_lba_path)[1].lstrip('.')
                if not ext:
                    ext = "png"
                cuid = self.cuid_generator()
                filename = f"{well_id}-lba-{start}_{end}-{cuid}.{ext}"
                dst_path = os.path.join(output_lba_dir, filename).replace("\\", "/")
                
                try:
                    self.image_storage.copy_image(orig_lba_path, dst_path)
                    new_lba_path = os.path.join(config.dataset.images.images_lba_folder, filename).replace("\\", "/")
                except Exception as e:
                    self.logger.error(f"Failed to copy LBA image {orig_lba_path}: {e}")

            row_dict["sludge_image_path"] = new_sludge_path
            row_dict["lba_image_path"] = new_lba_path
            row_dict["is_augmented"] = False

            processed_rows.append(row_dict)
            real_rows_with_images.append(row_dict)

        # 6. Apply Augmentation if enabled
        aug_cfg = config.dataset.augmentation
        if aug_cfg.enabled and (aug_cfg.enable_rotate or aug_cfg.enable_crop) and real_rows_with_images:
            self.logger.info(f"Applying image augmentation (ratio: {aug_cfg.ratio}x)")
            os.makedirs(output_sludge_aug_dir, exist_ok=True)
            os.makedirs(output_lba_aug_dir, exist_ok=True)

            for base_row in real_rows_with_images:
                well_id = int(base_row["well_id"])
                start = int(base_row["interval_start"])
                end = int(base_row["interval_end"])
                
                orig_sludge = base_row["sludge_image_path"]
                orig_lba = base_row["lba_image_path"]

                for _ in range(aug_cfg.ratio):
                    aug_row = dict(base_row)
                    aug_row["is_augmented"] = True

                    # Augment Sludge Image
                    real_orig_sludge = os.path.join(output_base, orig_sludge).replace("\\", "/") if orig_sludge else ""
                    if real_orig_sludge and os.path.exists(real_orig_sludge):
                        ext = os.path.splitext(real_orig_sludge)[1].lstrip('.')
                        if not ext:
                            ext = "png"
                        cuid = self.cuid_generator()
                        filename = f"{well_id}-sludge-{start}_{end}-{cuid}.{ext}"
                        dst_path = os.path.join(output_sludge_aug_dir, filename).replace("\\", "/")
                        
                        try:
                            self.image_storage.create_augmented_image(
                                src_path=real_orig_sludge,
                                dst_path=dst_path,
                                enable_rotate=aug_cfg.enable_rotate,
                                enable_crop=aug_cfg.enable_crop
                            )
                            aug_row["sludge_image_path"] = os.path.join(config.dataset.images.images_sludge_augmented_folder, filename).replace("\\", "/")
                        except Exception as e:
                            self.logger.error(f"Failed to augment sludge image {real_orig_sludge}: {e}")
                            aug_row["sludge_image_path"] = ""
                    else:
                        aug_row["sludge_image_path"] = ""

                    # Augment LBA Image
                    real_orig_lba = os.path.join(output_base, orig_lba).replace("\\", "/") if orig_lba else ""
                    if real_orig_lba and os.path.exists(real_orig_lba):
                        ext = os.path.splitext(real_orig_lba)[1].lstrip('.')
                        if not ext:
                            ext = "png"
                        cuid = self.cuid_generator()
                        filename = f"{well_id}-lba-{start}_{end}-{cuid}.{ext}"
                        dst_path = os.path.join(output_lba_aug_dir, filename).replace("\\", "/")
                        
                        try:
                            self.image_storage.create_augmented_image(
                                src_path=real_orig_lba,
                                dst_path=dst_path,
                                enable_rotate=aug_cfg.enable_rotate,
                                enable_crop=aug_cfg.enable_crop
                            )
                            aug_row["lba_image_path"] = os.path.join(config.dataset.images.images_lba_augmented_folder, filename).replace("\\", "/")
                        except Exception as e:
                            self.logger.error(f"Failed to augment LBA image {real_orig_lba}: {e}")
                            aug_row["lba_image_path"] = ""
                    else:
                        aug_row["lba_image_path"] = ""

                    processed_rows.append(aug_row)

        if not processed_rows:
            self.logger.warning("No records were generated in the dataset (all Excel rows skipped/no images found)")
            df_out = pd.DataFrame(columns=list(rename_map.values()) + ["sludge_image_path", "lba_image_path", "is_augmented"])
        else:
            df_out = pd.DataFrame(processed_rows)

        # 7. Export dataset simultaneously to CSV and Parquet
        self.export_use_case.execute(df_out, output_base, "metadata")
        self.logger.info("Dataset generated and exported successfully as metadata.csv and metadata.parquet")

        return ignored_cols
