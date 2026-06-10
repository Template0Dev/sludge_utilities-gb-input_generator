"""
Configuration domain models.
Domain layer.
"""

from dataclasses import dataclass, field
from typing import Dict, Any


@dataclass
class ImagesConfig:
    """Configuration for image mapping names."""
    sludge_file_name_mapping: str = "Шлам"
    lba_file_name_mapping: str = "ЛБА"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ImagesConfig":
        return cls(
            sludge_file_name_mapping=data.get("sludge_file_name_mapping", "Шлам"),
            lba_file_name_mapping=data.get("lba_file_name_mapping", "ЛБА")
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sludge_file_name_mapping": self.sludge_file_name_mapping,
            "lba_file_name_mapping": self.lba_file_name_mapping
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
    excel_file_name: str = "input/input_data.xlsx"
    excel_target_sheet: str = "Лист1"
    rename_mapping: Dict[str, str] = field(default_factory=dict)
    images: ImagesConfig = field(default_factory=ImagesConfig)
    augmentation: AugmentationConfig = field(default_factory=AugmentationConfig)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DatasetConfig":
        images_data = data.get("images", {})
        aug_data = data.get("augmentation", {})
        return cls(
            excel_file_name=data.get("excel_file_name", "input/input_data.xlsx"),
            excel_target_sheet=data.get("excel_target_sheet", "Лист1"),
            rename_mapping=dict(data.get("rename_mapping", {})),
            images=ImagesConfig.from_dict(images_data),
            augmentation=AugmentationConfig.from_dict(aug_data)
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "excel_file_name": self.excel_file_name,
            "excel_target_sheet": self.excel_target_sheet,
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
