"""
Merge datasets usecase.
Application layer.
"""

import os
import shutil
from typing import Any, List
import pandas as pd
from ml_input_generator.application.use_cases.export_dataset import ExportDatasetUseCase


class MergeDatasetsUseCase:
    """Use case to merge multiple CSV or Parquet files into a single master dataset."""

    def __init__(self, export_use_case: ExportDatasetUseCase, logger: Any):
        self.export_use_case = export_use_case
        self.logger = logger

    def execute(
        self,
        file_paths: List[str],
        output_dir: str,
        base_name: str = "merged_metadata",
        drop_duplicates: bool = True,
        copy_images: bool = True
    ) -> None:
        """Merge a list of file paths (CSV or Parquet) and save the merged result in output_dir."""
        if not file_paths:
            self.logger.warning("No file paths provided for merging")
            return

        for path in file_paths:
            if not os.path.exists(path):
                self.logger.warning(f"File not found for merging: {path}")

        csv_paths = [p for p in file_paths if p.endswith(".csv") and os.path.exists(p)]
        parquet_paths = [p for p in file_paths if p.endswith(".parquet") and os.path.exists(p)]

        if not csv_paths and not parquet_paths:
            self.logger.error("No valid datasets found to merge")
            raise ValueError("No valid datasets found to merge")

        if csv_paths:
            self.logger.info(f"Merging {len(csv_paths)} CSV datasets: {csv_paths}")
            csv_dfs = []
            for path in csv_paths:
                try:
                    df = pd.read_csv(path)
                    df.columns = [c.strip() for c in df.columns]
                    df = self._resolve_paths_on_load(df, path)
                    csv_dfs.append(df)
                except Exception as e:
                    self.logger.error(f"Error reading CSV {path} for merge: {e}")
            
            if csv_dfs:
                merged_csv_df = pd.concat(csv_dfs, ignore_index=True)
                if drop_duplicates:
                    subset = ["well_id", "interval_start", "interval_end"]
                    existing_subset = []
                    for col in subset:
                        matching = [c for c in merged_csv_df.columns if c.strip() == col]
                        if matching:
                            existing_subset.append(matching[0])
                    
                    is_aug_cols = [c for c in merged_csv_df.columns if c.strip() == "is_augmented"]
                    if is_aug_cols:
                        col_name = is_aug_cols[0]
                        is_aug_mask = merged_csv_df[col_name].apply(
                            lambda x: str(x).strip().lower() in ('true', '1', 't') if not isinstance(x, bool) else x
                        )
                        df_aug = merged_csv_df[is_aug_mask]
                        df_non_aug = merged_csv_df[~is_aug_mask]
                        
                        if existing_subset:
                            df_non_aug = df_non_aug.drop_duplicates(subset=existing_subset)
                        else:
                            df_non_aug = df_non_aug.drop_duplicates()
                        
                        merged_csv_df = pd.concat([df_non_aug, df_aug]).sort_index().reset_index(drop=True)
                    else:
                        if existing_subset:
                            merged_csv_df = merged_csv_df.drop_duplicates(subset=existing_subset).reset_index(drop=True)
                        else:
                            merged_csv_df = merged_csv_df.drop_duplicates().reset_index(drop=True)
                
                if copy_images:
                    merged_csv_df = self._copy_dataset_images(merged_csv_df, output_dir)
                
                self.export_use_case.execute(merged_csv_df, output_dir, base_name, formats=["csv"])
                self.logger.info(f"Merged CSV dataset saved to {output_dir} as {base_name}.csv")

        if parquet_paths:
            self.logger.info(f"Merging {len(parquet_paths)} Parquet datasets: {parquet_paths}")
            parquet_dfs = []
            for path in parquet_paths:
                try:
                    df = pd.read_parquet(path)
                    df.columns = [c.strip() for c in df.columns]
                    df = self._resolve_paths_on_load(df, path)
                    parquet_dfs.append(df)
                except Exception as e:
                    self.logger.error(f"Error reading Parquet {path} for merge: {e}")
            
            if parquet_dfs:
                merged_parquet_df = pd.concat(parquet_dfs, ignore_index=True)
                if drop_duplicates:
                    subset = ["well_id", "interval_start", "interval_end"]
                    existing_subset = []
                    for col in subset:
                        matching = [c for c in merged_parquet_df.columns if c.strip() == col]
                        if matching:
                            existing_subset.append(matching[0])
                    
                    is_aug_cols = [c for c in merged_parquet_df.columns if c.strip() == "is_augmented"]
                    if is_aug_cols:
                        col_name = is_aug_cols[0]
                        is_aug_mask = merged_parquet_df[col_name].apply(
                            lambda x: str(x).strip().lower() in ('true', '1', 't') if not isinstance(x, bool) else x
                        )
                        df_aug = merged_parquet_df[is_aug_mask]
                        df_non_aug = merged_parquet_df[~is_aug_mask]
                        
                        if existing_subset:
                            df_non_aug = df_non_aug.drop_duplicates(subset=existing_subset)
                        else:
                            df_non_aug = df_non_aug.drop_duplicates()
                        
                        merged_parquet_df = pd.concat([df_non_aug, df_aug]).sort_index().reset_index(drop=True)
                    else:
                        if existing_subset:
                            merged_parquet_df = merged_parquet_df.drop_duplicates(subset=existing_subset).reset_index(drop=True)
                        else:
                            merged_parquet_df = merged_parquet_df.drop_duplicates().reset_index(drop=True)
                
                if copy_images:
                    merged_parquet_df = self._copy_dataset_images(merged_parquet_df, output_dir)
                
                self.export_use_case.execute(merged_parquet_df, output_dir, base_name, formats=["parquet"])
                self.logger.info(f"Merged Parquet dataset saved to {output_dir} as {base_name}.parquet")

    def _resolve_paths_on_load(self, df: pd.DataFrame, metadata_path: str) -> pd.DataFrame:
        """Resolve all image paths to project-root relative paths based on the metadata file directory."""
        image_cols = [c for c in df.columns if c.strip() in ("sludge_image_path", "lba_image_path")]
        base_dir = os.path.dirname(metadata_path)
        
        # Standard folder names, in order of specificity
        standard_folders = [
            "images-sludge-augmented",
            "images-lba-augmented",
            "images-sludge",
            "images-lba"
        ]
        
        for col in image_cols:
            new_paths = []
            for val in df[col]:
                if pd.isna(val) or not isinstance(val, str) or val.strip() in ("", "-"):
                    new_paths.append(val)
                    continue
                
                p = val.strip()
                # 1. Try as-is
                if os.path.exists(p):
                    new_paths.append(p)
                    continue
                
                # 2. Try slicing from standard image folder name to tolerate renamed dataset folders
                sliced_path = None
                for folder in standard_folders:
                    if folder in p:
                        idx = p.find(folder)
                        sliced_path = p[idx:]
                        break
                
                if sliced_path:
                    rel = os.path.join(base_dir, sliced_path).replace("\\", "/")
                    if os.path.exists(rel):
                        new_paths.append(rel)
                        continue
                
                # 3. Fallback to direct relative join
                rel_direct = os.path.join(base_dir, p).replace("\\", "/")
                if os.path.exists(rel_direct):
                    new_paths.append(rel_direct)
                else:
                    new_paths.append(p)
            df[col] = new_paths
        return df

    def _copy_dataset_images(self, df: pd.DataFrame, output_dir: str) -> pd.DataFrame:
        """Copy referenced images from their original locations to the target output_dir."""
        # Find sludge and LBA image path columns dynamically
        image_cols = [c for c in df.columns if c.strip() in ("sludge_image_path", "lba_image_path")]
        
        for col in image_cols:
            new_paths = []
            for val in df[col]:
                if pd.isna(val) or not isinstance(val, str) or val.strip() in ("", "-"):
                    new_paths.append(val)
                    continue
                
                src_path = val.strip()
                if not os.path.exists(src_path):
                    self.logger.warning(f"Referenced image file not found: {src_path}")
                    new_paths.append(val)
                    continue
                
                # Extract image folder name (e.g. images-sludge) and the filename
                dir_path, filename = os.path.split(src_path)
                folder_name = os.path.basename(dir_path)
                target_folder = os.path.join(output_dir, folder_name)
                
                os.makedirs(target_folder, exist_ok=True)
                dst_path = os.path.join(target_folder, filename)
                
                try:
                    shutil.copy2(src_path, dst_path)
                    # Save path relative to output_dir
                    rel_path = os.path.join(folder_name, filename).replace("\\", "/")
                    new_paths.append(rel_path)
                except Exception as e:
                    self.logger.error(f"Failed to copy image {src_path} to {dst_path}: {e}")
                    new_paths.append(val)
            
            df[col] = new_paths
        return df
