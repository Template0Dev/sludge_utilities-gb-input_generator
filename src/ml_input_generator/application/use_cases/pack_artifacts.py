"""
Pack artifacts usecase.
Application layer.
"""

from datetime import datetime
import os
from typing import Any, Optional
from ml_input_generator.application.interfaces.archive_service import ArchiveService


class PackArtifactsUseCase:
    """Use case to package output files into a timestamped ZIP archive inside artifacts/."""

    def __init__(self, archive_service: ArchiveService, logger: Any):
        self.archive_service = archive_service
        self.logger = logger

    def execute(
        self,
        output_dir: str,
        artifacts_dir: str,
        compression_algorithm: str = "ZSTD",
        compression_level: Optional[int] = None
    ) -> str:
        """Compress output_dir into artifacts/dataset_artifact_YYYYMMDD_HHMMSS.zip."""
        self.logger.info("Packing output files into a ZIP archive inside artifacts")

        if not os.path.exists(output_dir):
            self.logger.error(f"Output directory '{output_dir}' does not exist")
            raise FileNotFoundError(f"Output directory '{output_dir}' does not exist")

        files = [f for f in os.listdir(output_dir) if f != ".gitkeep"]
        if not files:
            self.logger.error("No generated dataset files to pack in output folder")
            raise ValueError("No files to pack in output folder")

        os.makedirs(artifacts_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder_name = os.path.basename(output_dir)
        suffix = f"_{folder_name}" if folder_name and folder_name != "output" else ""
        zip_filename = f"dataset_artifact{suffix}_{timestamp}.zip"
        zip_path = os.path.join(artifacts_dir, zip_filename)

        self.archive_service.create_zip(
            source_dir=output_dir,
            target_zip_path=zip_path,
            compression_algorithm=compression_algorithm,
            compression_level=compression_level
        )
        self.logger.info(f"Successfully packaged output files into {zip_path}")
        return zip_path
