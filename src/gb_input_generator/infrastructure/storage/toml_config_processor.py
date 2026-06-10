"""
TOML Configuration Processor.
Infrastructure layer.
"""

import os
import tomllib
import toml
from gb_input_generator.application.interfaces.config_repository import ConfigRepository
from gb_input_generator.domain.models.config import Config


class TOMLConfigProcessor(ConfigRepository):
    """Processor to load and save configuration using TOML format."""

    def load(self, path: str) -> Config:
        """Load configuration from TOML file. Returns defaults if file is missing/invalid."""
        if not os.path.exists(path):
            # Return default configuration
            return Config()
        try:
            with open(path, "rb") as f:
                data = tomllib.load(f)
            return Config.from_dict(data)
        except Exception:
            # Fallback to default on parse error
            return Config()

    def save(self, config: Config, path: str) -> None:
        """Save configuration to TOML file."""
        data = config.to_dict()
        # Ensure parent directory exists
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            toml.dump(data, f)
