"""
Joblib Parquet Dataset Processor.
Infrastructure layer.
"""

import os
import tempfile
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from joblib import Parallel, delayed
from ml_input_generator.application.interfaces.dataset_exporter import DatasetExporter


class JoblibDatasetProcessor(DatasetExporter):
    """Parquet dataset exporter using joblib for parallel chunks export."""

    def export(self, df: pd.DataFrame, target_path: str) -> None:
        """Saves a pandas DataFrame as a Parquet file by parallelizing chunk writes using joblib."""
        if df.empty:
            # Create an empty parquet file
            df.to_parquet(target_path, engine="pyarrow")
            return

        # Clean up object columns to be homogeneous strings/None for pyarrow
        df = df.copy()
        for col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].apply(lambda x: str(x) if pd.notnull(x) else None)

        # Determine number of chunks (limit to 4 or size of DataFrame)
        num_chunks = min(4, len(df))
        if num_chunks <= 1:
            df.to_parquet(target_path, engine="pyarrow")
            return

        # Split DataFrame into chunks
        chunk_size = int(np.ceil(len(df) / num_chunks))
        chunks = [df.iloc[i : i + chunk_size] for i in range(0, len(df), chunk_size)]

        # Helper function to write a chunk to a temporary file
        def _write_temp_chunk(chunk: pd.DataFrame, path: str) -> str:
            table = pa.Table.from_pandas(chunk)
            pq.write_table(table, path)
            return path

        # Create a temporary directory to write the chunk files
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_paths = [os.path.join(tmpdir, f"chunk_{i}.parquet") for i in range(num_chunks)]

            # Run parallel writes using joblib
            Parallel(n_jobs=-1)(
                delayed(_write_temp_chunk)(chunks[i], temp_paths[i])
                for i in range(num_chunks)
            )

            # Read back PyArrow tables and concatenate them
            tables = [pq.read_table(tp) for tp in temp_paths]
            merged_table = pa.concat_tables(tables)

            # Ensure parent output directory exists
            os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
            
            # Write final Parquet file
            pq.write_table(merged_table, target_path)
