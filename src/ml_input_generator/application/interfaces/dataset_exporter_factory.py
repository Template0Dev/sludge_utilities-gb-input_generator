"""
Dataset exporter factory.
Application layer.
"""

from typing import Dict
from ml_input_generator.application.interfaces.dataset_exporter import DatasetExporter


class DatasetExporterFactory:
    """Factory to resolve dataset exporter based on format."""

    def __init__(self, exporters: Dict[str, DatasetExporter]):
        self._exporters = exporters

    def get_exporter(self, format_name: str) -> DatasetExporter:
        """Resolve exporter by format name (e.g. 'csv', 'parquet')."""
        exporter = self._exporters.get(format_name.lower())
        if not exporter:
            raise ValueError(f"Unsupported export format: {format_name}")
        return exporter
