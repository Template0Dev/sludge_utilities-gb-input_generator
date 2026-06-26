"""Input folder resolution."""

import os
from typing import Any


DEFAULT_INPUT_FOLDER = "input"


def resolve_input_folder(value: Any) -> str:
    """Return a usable configured input folder, or the default folder."""
    if not isinstance(value, str) or not value.strip():
        return DEFAULT_INPUT_FOLDER

    folder = value.strip()
    if not os.path.isdir(folder):
        return DEFAULT_INPUT_FOLDER

    return folder
