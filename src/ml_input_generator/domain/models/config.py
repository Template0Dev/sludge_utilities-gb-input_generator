"""
Configuration domain models.
Domain layer.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List


@dataclass
class ImagesConfig:
    """Configuration for image mapping names and folder paths."""
    sludge_file_name_mapping: str = "Шлам"
    lba_file_name_mapping: str = "ЛБА"
    images_sludge_folder: str = "images-sludge"
    images_lba_folder: str = "images-lba"
    images_sludge_augmented_folder: str = "images-sludge-augmented"
    images_lba_augmented_folder: str = "images-lba-augmented"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ImagesConfig":
        return cls(
            sludge_file_name_mapping=data.get("sludge_file_name_mapping", "Шлам"),
            lba_file_name_mapping=data.get("lba_file_name_mapping", "ЛБА"),
            images_sludge_folder=data.get("images_sludge_folder", "images-sludge"),
            images_lba_folder=data.get("images_lba_folder", "images-lba"),
            images_sludge_augmented_folder=data.get("images_sludge_augmented_folder", "images-sludge-augmented"),
            images_lba_augmented_folder=data.get("images_lba_augmented_folder", "images-lba-augmented")
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sludge_file_name_mapping": self.sludge_file_name_mapping,
            "lba_file_name_mapping": self.lba_file_name_mapping,
            "images_sludge_folder": self.images_sludge_folder,
            "images_lba_folder": self.images_lba_folder,
            "images_sludge_augmented_folder": self.images_sludge_augmented_folder,
            "images_lba_augmented_folder": self.images_lba_augmented_folder
        }


@dataclass
class AugmentationConfig:
    """Configuration for dataset image augmentation."""
    enabled: bool = False
    ratio: int = 5
    enable_rotate: bool = True
    enable_crop: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AugmentationConfig":
        return cls(
            enabled=data.get("enabled", False),
            ratio=data.get("ratio", 5),
            enable_rotate=data.get("enable_rotate", True),
            enable_crop=data.get("enable_crop", True)
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "ratio": self.ratio,
            "enable_rotate": self.enable_rotate,
            "enable_crop": self.enable_crop
        }


@dataclass
class DatasetConfig:
    """Configuration for dataset generation."""
    input_folder: str = "input"
    excel_file_name: str = "input_data.xlsx"
    excel_target_sheet: str = "Лист1"
    replace_nan: bool = True
    values_to_replace: List[str] = field(default_factory=lambda: ["-", ""])
    compression_algorithm: str = "ZSTD"
    compression_level: int = 3
    rename_mapping: Dict[str, str] = field(default_factory=dict)
    images: ImagesConfig = field(default_factory=ImagesConfig)
    augmentation: AugmentationConfig = field(default_factory=AugmentationConfig)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DatasetConfig":
        images_data = data.get("images", {})
        aug_data = data.get("augmentation", {})
        input_folder = data.get("input_folder", "input")
        if not isinstance(input_folder, str) or not input_folder.strip():
            input_folder = "input"
        else:
            input_folder = input_folder.strip()
        return cls(
            input_folder=input_folder,
            excel_file_name=data.get("excel_file_name", "input_data.xlsx"),
            excel_target_sheet=data.get("excel_target_sheet", "Лист1"),
            replace_nan=data.get("replace_nan", True),
            values_to_replace=list(data.get("values_to_replace", ["-", ""])),
            compression_algorithm=data.get("compression_algorithm", "ZSTD"),
            compression_level=int(data.get("compression_level", 3)),
            rename_mapping=dict(data.get("rename_mapping", {})),
            images=ImagesConfig.from_dict(images_data),
            augmentation=AugmentationConfig.from_dict(aug_data)
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "input_folder": self.input_folder,
            "excel_file_name": self.excel_file_name,
            "excel_target_sheet": self.excel_target_sheet,
            "replace_nan": self.replace_nan,
            "values_to_replace": self.values_to_replace,
            "compression_algorithm": self.compression_algorithm,
            "compression_level": self.compression_level,
            "rename_mapping": self.rename_mapping,
            "images": self.images.to_dict(),
            "augmentation": self.augmentation.to_dict()
        }


@dataclass
class Config:
    """Root configuration class."""
    dataset: DatasetConfig = field(default_factory=DatasetConfig)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        dataset_data = data.get("dataset", {})
        return cls(
            dataset=DatasetConfig.from_dict(dataset_data)
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dataset": self.dataset.to_dict()
        }
