"""
Config repository interface.
Application layer.
"""

from abc import ABC, abstractmethod
from ml_input_generator.domain.models.config import Config


class ConfigRepository(ABC):
    """Interface for configuration persistence."""

    @abstractmethod
    def load(self, path: str) -> Config:
        """Load configuration from TOML path."""
        pass

    @abstractmethod
    def save(self, config: Config, path: str) -> None:
        """Save configuration to TOML path."""
        pass
